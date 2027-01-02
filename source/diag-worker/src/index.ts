import { env } from "cloudflare:workers";

// Reçoit les diagnostics envoyés par Dormer et crée un ticket dans le dépôt GitHub privé.
// La clé GitHub reste ici (secret Cloudflare) : l'app n'en contient plus aucune, donc personne
// ne peut l'en extraire pour lire les diagnostics des autres.
// Rien n'est journalisé : le contenu ne fait que passer.

const MAX_TITLE = 200;
const MAX_BODY = 60_000;
const KEEP_DAYS = 365; // durée de conservation annoncée sur la page de confidentialité
const MAX_IMAGES = 10;
const MAX_IMAGE_BYTES = 1_500_000; // décodée
// 10 images de 1,5 Mo en base64 font un peu plus de 20 Mo : marge pour le JSON autour
const MAX_REQUEST = 21_500_000;
const MAX_REPLY = 5000;
const USER_MARKER = "<!-- dormer-user -->";

const gh = (path: string, init: RequestInit = {}) =>
	fetch(`https://api.github.com${path}`, {
		...init,
		headers: {
			Accept: "application/vnd.github+json",
			Authorization: `Bearer ${env.GITHUB_TOKEN}`,
			"User-Agent": "Dormer-Diagnostics",
			"Content-Type": "application/json",
			...init.headers,
		},
	});

const json = (data: unknown, status = 200) =>
	new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

type Upload = { type: string; data: string };
type Prepared = { ext: "jpg" | "png"; data: string };

const EXT: Record<string, "jpg" | "png"> = { "image/jpeg": "jpg", "image/png": "png" };
const BASE64 = /^[A-Za-z0-9+/]+={0,2}$/;

/// Vérifie le champ `images` (≤10, jpeg/png, ≤1,5 Mo décodée, signature du fichier) avant tout envoi.
function checkImages(value: unknown): Prepared[] | Response {
	if (value === undefined || value === null) return [];
	if (!Array.isArray(value)) return json({ error: "images" }, 400);
	if (value.length > MAX_IMAGES) return json({ error: "images-count" }, 413);
	const out: Prepared[] = [];
	for (const item of value as Partial<Upload>[]) {
		if (!item || typeof item.type !== "string" || typeof item.data !== "string")
			return json({ error: "images" }, 400);
		const ext = EXT[item.type];
		const data = item.data;
		if (!ext || data.length < 16 || data.length % 4 !== 0 || !BASE64.test(data))
			return json({ error: "image-type" }, 400);
		const pad = data.endsWith("==") ? 2 : data.endsWith("=") ? 1 : 0;
		if ((data.length / 4) * 3 - pad > MAX_IMAGE_BYTES) return json({ error: "image-size" }, 413);
		const head = Array.from(atob(data.slice(0, 16)), (c) => c.charCodeAt(0));
		const ok =
			ext === "jpg"
				? head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff
				: head[0] === 0x89 && head[1] === 0x50 && head[2] === 0x4e && head[3] === 0x47;
		if (!ok) return json({ error: "image-type" }, 400);
		out.push({ ext, data });
	}
	return out;
}

/// Range les images dans le dépôt privé et renvoie leur dossier et la section « ### Captures » ("" sans image).
/// Une image refusée en route : celles déjà rangées sont effacées, aucun ticket ne les citerait et la purge ne les verrait pas.
async function storeImages(images: Prepared[]): Promise<{ dir: string; text: string } | null> {
	if (!images.length) return { dir: "", text: "" };
	const uuid = crypto.randomUUID();
	const dir = `images/${uuid}`;
	const lines: string[] = [];
	for (const [i, img] of images.entries()) {
		const path = `${dir}/${i + 1}.${img.ext}`;
		const res = await gh(`/repos/${env.REPO}/contents/${path}`, {
			method: "PUT",
			body: JSON.stringify({ message: "capture", content: img.data }),
		});
		if (res.status !== 201 && res.status !== 200) {
			await dropImages(uuid);
			return null;
		}
		lines.push(`![capture ${i + 1}](https://github.com/${env.REPO}/blob/main/${path}?raw=true)`);
	}
	return { dir: uuid, text: `\n\n### Captures\n\n${lines.join("\n")}` };
}

/// Efface du dépôt le dossier `images/<uuid>/`.
async function dropImages(dir: string): Promise<void> {
	if (!dir) return;
	const res = await gh(`/repos/${env.REPO}/contents/images/${dir}`);
	if (!res.ok) return;
	const files = (await res.json()) as { path: string; sha: string }[];
	for (const f of Array.isArray(files) ? files : [])
		await gh(`/repos/${env.REPO}/contents/${f.path}`, {
			method: "DELETE",
			body: JSON.stringify({ message: "effacé", sha: f.sha }),
		});
}

const hex = (bytes: Uint8Array) =>
	Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
const sha256 = async (text: string) =>
	hex(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text))));

function sameHash(a: string, b: string): boolean {
	let diff = a.length ^ b.length;
	for (let i = 0; i < Math.max(a.length, b.length); i++)
		diff |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
	return diff === 0;
}

let threadsReady = false;
async function threadsTable(): Promise<void> {
	if (threadsReady) return;
	await env.STATS.exec(
		"CREATE TABLE IF NOT EXISTS threads (token_hash TEXT PRIMARY KEY, issue INTEGER NOT NULL, created TEXT NOT NULL)",
	);
	threadsReady = true;
}

/// Contrôles communs : méthode, User-Agent, limite par adresse (clé propre à chaque route).
async function guard(request: Request, method: string, route: string): Promise<Response | null> {
	if (request.method !== method) return json({ error: "method" }, 405);
	if (!request.headers.get("User-Agent")?.startsWith("Dormer"))
		return json({ error: "client" }, 403);
	const ip = request.headers.get("CF-Connecting-IP") ?? "?";
	// Lectures (fil et images) : limite plus large, une réponse peut porter 10 images
	const limiter = method === "GET" ? env.READ_LIMIT : env.LIMIT;
	const { success } = await limiter.limit({ key: `${route}:${ip}` });
	if (!success) return json({ error: "rate" }, 429);
	return null;
}

async function receive(request: Request): Promise<Response> {
	if (request.method !== "POST") return json({ error: "method" }, 405);
	if (!request.headers.get("User-Agent")?.startsWith("Dormer-Diagnostics"))
		return json({ error: "client" }, 403);

	// Une adresse ne peut envoyer que quelques diagnostics par minute (contre le spam)
	const ip = request.headers.get("CF-Connecting-IP") ?? "?";
	const { success } = await env.LIMIT.limit({ key: ip });
	if (!success) return json({ error: "rate" }, 429);

	const raw = await request.text();
	if (raw.length > MAX_REQUEST) return json({ error: "size" }, 413);
	let data: { title?: unknown; body?: unknown; images?: unknown; replies?: unknown };
	try {
		data = JSON.parse(raw);
	} catch {
		return json({ error: "json" }, 400);
	}
	const { title, body } = data;
	if (typeof title !== "string" || typeof body !== "string" || !title.trim() || !body.trim())
		return json({ error: "fields" }, 400);
	if (title.length > MAX_TITLE || body.length > MAX_BODY) return json({ error: "size" }, 413);
	if (!body.startsWith("## Diagnostic Dormer")) return json({ error: "format" }, 400);
	const images = checkImages(data.images);
	if (images instanceof Response) return images;

	const captures = await storeImages(images);
	if (captures === null) return json({ error: "github" }, 502);

	const res = await gh(`/repos/${env.REPO}/issues`, {
		method: "POST",
		body: JSON.stringify({ title, body: body + captures.text }),
	});
	if (res.status !== 201) {
		await dropImages(captures.dir);
		return json({ error: "github", status: res.status }, 502);
	}
	const issue = (await res.json()) as { number?: number };
	const number = issue.number ?? 0;
	if (data.replies !== true) return json({ number }, 201);

	const token = hex(crypto.getRandomValues(new Uint8Array(32)));
	try {
		await threadsTable();
		await env.STATS.prepare("INSERT INTO threads (token_hash, issue, created) VALUES (?1, ?2, ?3)")
			.bind(await sha256(token), number, new Date().toISOString())
			.run();
	} catch {
		// Le ticket existe déjà : une erreur ferait renvoyer le rapport, en double. Sans code, l'app annonce une réponse par e-mail.
		return json({ number }, 201);
	}
	return json({ number, token }, 201);
}

// ── Réponses aux rapports (voir REPONSES.md) ───────────────────────────────────────────────

type Thread = { issue: number };
type Comment = {
	id: number;
	body?: string;
	body_html?: string;
	created_at: string;
	author_association?: string;
	user?: { login?: string };
	issue_url?: string;
};

/// Titre laissé par la purge quand la clé GitHub ne peut pas supprimer un ticket.
const ERASED = "[effacé]";

/// Code secret (Bearer) → ticket. 401 si le code est inconnu, 410 si le ticket est effacé, ou fermé quand on veut écrire.
/// Un ticket fermé se lit encore : la dernière réponse part souvent avec la fermeture.
async function authenticate(request: Request, writing = false): Promise<Thread | Response> {
	const token = /^Bearer ([0-9a-f]{64})$/.exec(request.headers.get("Authorization") ?? "")?.[1];
	if (!token) return json({ error: "auth" }, 401);
	await threadsTable();
	const hash = await sha256(token);
	const row = await env.STATS.prepare("SELECT token_hash, issue FROM threads WHERE token_hash = ?1")
		.bind(hash)
		.first<{ token_hash: string; issue: number }>();
	if (!row || !sameHash(row.token_hash, hash)) return json({ error: "auth" }, 401);
	const res = await gh(`/repos/${env.REPO}/issues/${row.issue}`);
	if (res.status === 404 || res.status === 410) return json({ error: "gone" }, 410);
	if (!res.ok) return json({ error: "github" }, 502);
	const issue = (await res.json()) as { state?: string; title?: string };
	if (issue.title === ERASED || (writing && issue.state !== "open"))
		return json({ error: "gone" }, 410);
	return { issue: row.issue };
}

/// "dormer" (propriétaire du dépôt), "user" (écrit par le Worker, marqué) ou null (tout le reste).
function kindOf(c: Comment): "dormer" | "user" | null {
	if ((c.body ?? "").startsWith(USER_MARKER)) return "user";
	const owner = env.REPO.split("/")[0].toLowerCase();
	if (c.author_association === "OWNER" && c.user?.login?.toLowerCase() === owner) return "dormer";
	return null;
}

const IMG_LINE =
	/^\s*(?:!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>)(?:\s*(?:!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>))*\s*$/;

function cleanBody(body: string): string {
	return body
		.replace(USER_MARKER, "")
		.split(/\r?\n/)
		.filter((l) => !IMG_LINE.test(l) && !/^#{1,6}\s*Captures\s*$/i.test(l.trim()))
		.join("\n")
		.replace(/\n{3,}/g, "\n\n")
		.trim();
}

const imageSources = (html: string) =>
	Array.from(html.matchAll(/<img\b[^>]*?\bsrc="([^"]+)"/gi), (m) => m[1].replaceAll("&amp;", "&"));

const FULL = { Accept: "application/vnd.github.full+json" };

/// GET /replies
async function readReplies(request: Request): Promise<Response> {
	const denied = await guard(request, "GET", "replies");
	if (denied) return denied;
	const thread = await authenticate(request);
	if (thread instanceof Response) return thread;

	const messages: unknown[] = [];
	for (let page = 1; page <= 5; page++) {
		const res = await gh(
			`/repos/${env.REPO}/issues/${thread.issue}/comments?per_page=100&page=${page}`,
			{
				headers: FULL,
			},
		);
		if (!res.ok) return json({ error: "github" }, 502);
		const list = (await res.json()) as Comment[];
		for (const c of list) {
			const from = kindOf(c);
			if (!from) continue;
			messages.push({
				id: c.id,
				from,
				body: cleanBody(c.body ?? ""),
				created: c.created_at,
				images: imageSources(c.body_html ?? "").length,
			});
		}
		if (list.length < 100) break;
	}
	return json({ number: thread.issue, messages });
}

const SIGNED_HOST = /(^|\.)(github\.com|githubusercontent\.com)$/;

/// GET /replies/image?comment=<id>&n=<index>
async function readImage(request: Request): Promise<Response> {
	const denied = await guard(request, "GET", "replies-image");
	if (denied) return denied;
	const thread = await authenticate(request);
	if (thread instanceof Response) return thread;

	const url = new URL(request.url);
	const id = url.searchParams.get("comment") ?? "";
	const n = url.searchParams.get("n") ?? "";
	if (!/^\d{1,20}$/.test(id) || !/^\d{1,3}$/.test(n)) return json({ error: "params" }, 404);
	const res = await gh(`/repos/${env.REPO}/issues/comments/${id}`, { headers: FULL });
	if (!res.ok) return json({ error: "notfound" }, 404);
	const c = (await res.json()) as Comment;
	if (!c.issue_url?.endsWith(`/issues/${thread.issue}`) || !kindOf(c))
		return json({ error: "notfound" }, 404);
	const src = imageSources(c.body_html ?? "")[Number(n)];
	if (!src) return json({ error: "notfound" }, 404);

	let target: URL;
	try {
		target = new URL(src);
	} catch {
		return json({ error: "notfound" }, 404);
	}
	if (target.protocol !== "https:" || !SIGNED_HOST.test(target.hostname))
		return json({ error: "notfound" }, 404);

	// Images rangées par le Worker lui-même : on les relit avec la clé, par l'API du contenu
	const own = new RegExp(
		`^/${env.REPO}/(?:blob|raw)/[^/]+/(images/[0-9a-f-]{36}/\\d{1,2}\\.(?:jpg|png))$`,
	).exec(target.pathname);
	const img = own
		? await gh(`/repos/${env.REPO}/contents/${own[1]}`, {
				headers: { Accept: "application/vnd.github.raw+json" },
			})
		: await fetch(target, { headers: { "User-Agent": "Dormer-Diagnostics" } });
	if (!img.ok) return json({ error: "notfound" }, 404);
	let type = img.headers.get("Content-Type") ?? "";
	if (own) type = own[1].endsWith(".png") ? "image/png" : "image/jpeg";
	if (!type.startsWith("image/")) return json({ error: "notfound" }, 404);
	return new Response(img.body, {
		headers: { "Content-Type": type, "Cache-Control": "private, max-age=86400" },
	});
}

/// POST /replies
async function writeReply(request: Request): Promise<Response> {
	const denied = await guard(request, "POST", "replies-post");
	if (denied) return denied;
	const raw = await request.text();
	if (raw.length > MAX_REQUEST) return json({ error: "size" }, 413);
	let data: { body?: unknown; images?: unknown };
	try {
		data = JSON.parse(raw);
	} catch {
		return json({ error: "json" }, 400);
	}
	const text = typeof data.body === "string" ? data.body.trim() : "";
	if (!text) return json({ error: "fields" }, 400);
	if (text.length > MAX_REPLY) return json({ error: "size" }, 413);
	const images = checkImages(data.images);
	if (images instanceof Response) return images;
	const thread = await authenticate(request, true);
	if (thread instanceof Response) return thread;

	const captures = await storeImages(images);
	if (captures === null) return json({ error: "github" }, 502);
	const res = await gh(`/repos/${env.REPO}/issues/${thread.issue}/comments`, {
		method: "POST",
		body: JSON.stringify({ body: `${USER_MARKER}\n${text}${captures.text}` }),
	});
	if (res.status !== 201) {
		await dropImages(captures.dir);
		return json({ error: "github", status: res.status }, 502);
	}
	const { id } = (await res.json()) as { id?: number };
	return json({ id: id ?? 0 }, 201);
}

/// Une fois par jour : supprime les diagnostics de plus d'un an.
async function purge(): Promise<void> {
	const before = new Date(Date.now() - KEEP_DAYS * 86_400_000).toISOString().slice(0, 10);
	const q = encodeURIComponent(`repo:${env.REPO} is:issue created:<${before}`);
	// Les tickets déjà effacés, mais pas supprimés, sortent encore de la recherche : on les saute et on lit plus loin,
	// sinon ils prendraient toutes les places. Les derniers arrivés à un an d'abord. 1 000 résultats au plus chez GitHub.
	type Old = { number: number; node_id: string; title?: string; body?: string | null };
	const old: Old[] = [];
	for (let page = 1; page <= 10 && old.length < 50; page++) {
		const res = await gh(`/search/issues?q=${q}&sort=created&order=desc&per_page=100&page=${page}`);
		if (!res.ok) break;
		const { items = [] } = (await res.json()) as { items?: Old[] };
		old.push(...items.filter((i) => i.title !== ERASED));
		if (items.length < 100) break;
	}
	for (const issue of old.slice(0, 50)) {
		await purgeImages(issue.number, issue.body ?? "");
		await threadsTable()
			.then(() =>
				env.STATS.prepare("DELETE FROM threads WHERE issue = ?1").bind(issue.number).run(),
			)
			.catch(() => {});
		const del = await gh("/graphql", {
			method: "POST",
			body: JSON.stringify({
				query: "mutation($id: ID!) { deleteIssue(input: { issueId: $id }) { clientMutationId } }",
				variables: { id: issue.node_id },
			}),
		});
		const out = (await del.json().catch(() => ({}))) as { errors?: unknown[] };
		if (del.ok && !out.errors) continue;
		// La clé n'a pas le droit de supprimer : on efface au moins le contenu et on ferme le ticket
		await gh(`/repos/${env.REPO}/issues/${issue.number}`, {
			method: "PATCH",
			body: JSON.stringify({
				title: ERASED,
				body: "Diagnostic effacé après un an.",
				state: "closed",
			}),
		});
	}
}

/// Supprime du dépôt les dossiers `images/<uuid>/` cités dans le ticket et ses commentaires.
async function purgeImages(issue: number, body: string): Promise<void> {
	const texts = [body];
	for (let page = 1; page <= 5; page++) {
		const res = await gh(`/repos/${env.REPO}/issues/${issue}/comments?per_page=100&page=${page}`);
		if (!res.ok) break;
		const list = (await res.json()) as Comment[];
		for (const c of list) texts.push(c.body ?? "");
		if (list.length < 100) break;
	}
	const dirs = new Set(
		texts.flatMap((t) => Array.from(t.matchAll(/images\/([0-9a-f-]{36})\//g), (m) => m[1])),
	);
	for (const dir of dirs) await dropImages(dir);
}

// ── Statistiques anonymes ──────────────────────────────────────────────────────────────────
// L'app envoie une fois « install » (Mac neuf) ou « existing » (Dormer déjà là, jamais compté, à la mise à jour),
// même sans accord. Avec accord seulement : un « update » quand la version
// change, un « active » par jour d'utilisation, et la réponse à « Tout marche bien ? ». Aucun identifiant, aucune adresse IP
// gardée : on n'incrémente que des compteurs par jour (ex. 2026-11-26 / install = 4).

const EVENTS = new Set(["install", "existing", "update", "active"]);
const VERSION = /^\d{1,3}(\.\d{1,3}){0,3}$/;
const MACOS = /^\d{2}(\.\d{1,2}){0,2}$/;

let schemaReady = false;
async function count(metrics: string[]): Promise<void> {
	if (!schemaReady) {
		await env.STATS.exec(
			"CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, metric TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, metric))",
		);
		schemaReady = true;
	}
	const day = new Date().toISOString().slice(0, 10);
	const up = env.STATS.prepare(
		"INSERT INTO counts (day, metric, n) VALUES (?1, ?2, 1) ON CONFLICT (day, metric) DO UPDATE SET n = n + 1",
	);
	await env.STATS.batch(metrics.map((m) => up.bind(day, m)));
}

async function readSmall(request: Request): Promise<Record<string, unknown> | Response> {
	if (request.method !== "POST") return json({ error: "method" }, 405);
	if (!request.headers.get("User-Agent")?.startsWith("Dormer"))
		return json({ error: "client" }, 403);
	const ip = request.headers.get("CF-Connecting-IP") ?? "?";
	const { success } = await env.LIMIT.limit({ key: `stats:${ip}` });
	if (!success) return json({ error: "rate" }, 429);
	const raw = await request.text();
	if (raw.length > 500) return json({ error: "size" }, 413);
	try {
		const data = JSON.parse(raw);
		if (data && typeof data === "object" && !Array.isArray(data)) return data;
	} catch {}
	return json({ error: "json" }, 400);
}

/// POST /hello {"event":"install"|"existing"|"update"|"active","version":"0.8.1","macos":"15.2"}
async function hello(request: Request): Promise<Response> {
	const data = await readSmall(request);
	if (data instanceof Response) return data;
	const { event, version, macos } = data;
	if (typeof event !== "string" || !EVENTS.has(event)) return json({ error: "event" }, 400);
	if (typeof version !== "string" || !VERSION.test(version)) return json({ error: "version" }, 400);
	if (typeof macos !== "string" || !MACOS.test(macos)) return json({ error: "macos" }, 400);
	const metrics = [event, `${event}:v${version}`];
	if (event === "active") metrics.push(`macos:${macos.split(".")[0]}`);
	await count(metrics);
	return new Response(null, { status: 204 });
}

/// POST /feedback {"ok":true|false,"version":"0.8.1"}
async function feedback(request: Request): Promise<Response> {
	const data = await readSmall(request);
	if (data instanceof Response) return data;
	const { ok, version } = data;
	if (typeof ok !== "boolean") return json({ error: "ok" }, 400);
	if (typeof version !== "string" || !VERSION.test(version)) return json({ error: "version" }, 400);
	const m = ok ? "feedback:ok" : "feedback:ko";
	await count([m, `${m}:v${version}`]);
	return new Response(null, { status: 204 });
}

/// GET /stats (Authorization: Bearer <STATS_KEY>) : totaux et détail par jour, pour toi seul.
async function stats(request: Request): Promise<Response> {
	const key = env.STATS_KEY;
	if (!key || request.headers.get("Authorization") !== `Bearer ${key}`)
		return json({ error: "auth" }, 401);
	const exists = await env.STATS.prepare(
		"SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'counts'",
	).first();
	if (!exists) return json({ totals: {}, days: {} });
	const { results } = await env.STATS.prepare(
		"SELECT day, metric, n FROM counts ORDER BY day DESC, metric",
	).all<{
		day: string;
		metric: string;
		n: number;
	}>();
	const totals: Record<string, number> = {};
	const days: Record<string, Record<string, number>> = {};
	for (const { day, metric, n } of results) {
		(days[day] ??= {})[metric] = n;
		if (!metric.startsWith("active") && !metric.startsWith("macos"))
			totals[metric] = (totals[metric] ?? 0) + n;
	}
	return json({ totals, days });
}

export default {
	fetch(request) {
		const url = new URL(request.url);
		if (url.pathname === "/diagnostic") return receive(request);
		if (url.pathname === "/hello") return hello(request);
		if (url.pathname === "/feedback") return feedback(request);
		if (url.pathname === "/stats") return stats(request);
		if (url.pathname === "/replies")
			return request.method === "POST" ? writeReply(request) : readReplies(request);
		if (url.pathname === "/replies/image") return readImage(request);
		return new Response("Dormer diagnostics", { status: 404 });
	},
	async scheduled(_event, _env, ctx) {
		ctx.waitUntil(purge());
	},
} satisfies ExportedHandler;
