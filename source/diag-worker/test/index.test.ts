import { SELF } from "cloudflare:test";
import { afterEach, expect, it, vi } from "vite-plus/test";

const send = (body: unknown, headers: Record<string, string> = {}) =>
	SELF.fetch("https://diag.dormernotch.com/diagnostic", {
		method: "POST",
		headers: {
			"User-Agent": "Dormer-Diagnostics",
			"CF-Connecting-IP": crypto.randomUUID(),
			...headers,
		},
		body: typeof body === "string" ? body : JSON.stringify(body),
	});

const good = { title: "[D-1234-ABCD] Test", body: "## Diagnostic Dormer\nrien" };

afterEach(() => vi.restoreAllMocks());

it("crée le ticket sur GitHub sans jamais renvoyer la clé", async () => {
	const calls: Request[] = [];
	vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
		calls.push(new Request(input, init));
		return new Response(JSON.stringify({ number: 42 }), { status: 201 });
	});
	const res = await send(good);
	expect(res.status).toBe(201);
	expect(await res.json()).toEqual({ number: 42 });
	expect(calls).toHaveLength(1);
	expect(calls[0].url).toBe("https://api.github.com/repos/Zerdoxy741/dormer-diagnostics/issues");
	expect(calls[0].headers.get("Authorization")).toMatch(/^Bearer /);
});

it("refuse ce qui ne vient pas de Dormer", async () => {
	expect((await send(good, { "User-Agent": "curl/8" })).status).toBe(403);
	expect((await SELF.fetch("https://diag.dormernotch.com/diagnostic")).status).toBe(405);
	expect((await SELF.fetch("https://diag.dormernotch.com/")).status).toBe(404);
});

it("refuse les envois mal formés ou trop gros", async () => {
	const spy = vi.spyOn(globalThis, "fetch");
	expect((await send("pas du json")).status).toBe(400);
	expect((await send({ title: "x" })).status).toBe(400);
	expect((await send({ title: "x", body: "autre chose" })).status).toBe(400);
	expect(
		(await send({ title: "x", body: "## Diagnostic Dormer\n" + "a".repeat(70_000) })).status,
	).toBe(413);
	expect(spy).not.toHaveBeenCalled();
});

it("limite le nombre d'envois par adresse", async () => {
	vi.spyOn(globalThis, "fetch").mockImplementation(async () => new Response("{}", { status: 201 }));
	const ip = { "CF-Connecting-IP": "203.0.113.9" };
	const codes = [];
	for (let i = 0; i < 5; i++) codes.push((await send(good, ip)).status);
	expect(codes).toContain(429);
});

const post = (path: string, body: unknown, headers: Record<string, string> = {}) =>
	SELF.fetch(`https://diag.dormernotch.com${path}`, {
		method: "POST",
		headers: { "User-Agent": "Dormer/0.8.1", "CF-Connecting-IP": crypto.randomUUID(), ...headers },
		body: typeof body === "string" ? body : JSON.stringify(body),
	});

it("compte les installations et les jours actifs sans rien envoyer ailleurs", async () => {
	const spy = vi.spyOn(globalThis, "fetch");
	expect((await post("/hello", { event: "install", version: "0.8.1", macos: "15.2" })).status).toBe(
		204,
	);
	expect((await post("/hello", { event: "existing", version: "1.4", macos: "15.2" })).status).toBe(
		204,
	);
	expect((await post("/hello", { event: "active", version: "0.8.1", macos: "15.2" })).status).toBe(
		204,
	);
	expect((await post("/hello", { event: "update", version: "0.9", macos: "15.2" })).status).toBe(
		204,
	);
	expect((await post("/feedback", { ok: true, version: "0.8.1" })).status).toBe(204);
	expect((await post("/feedback", { ok: false, version: "0.8.1" })).status).toBe(204);
	expect(spy).not.toHaveBeenCalled();
	const { env } = await import("cloudflare:workers");
	const { results } = await env.STATS.prepare("SELECT metric, n FROM counts ORDER BY metric").all();
	expect(results).toEqual([
		{ metric: "active", n: 1 },
		{ metric: "active:v0.8.1", n: 1 },
		{ metric: "existing", n: 1 },
		{ metric: "existing:v1.4", n: 1 },
		{ metric: "feedback:ko", n: 1 },
		{ metric: "feedback:ko:v0.8.1", n: 1 },
		{ metric: "feedback:ok", n: 1 },
		{ metric: "feedback:ok:v0.8.1", n: 1 },
		{ metric: "install", n: 1 },
		{ metric: "install:v0.8.1", n: 1 },
		{ metric: "macos:15", n: 1 },
		{ metric: "update", n: 1 },
		{ metric: "update:v0.9", n: 1 },
	]);
});

it("refuse les statistiques mal formées", async () => {
	expect(
		(
			await post(
				"/hello",
				{ event: "install", version: "0.8.1", macos: "15" },
				{ "User-Agent": "curl/8" },
			)
		).status,
	).toBe(403);
	expect((await post("/hello", { event: "autre", version: "0.8.1", macos: "15" })).status).toBe(
		400,
	);
	expect(
		(await post("/hello", { event: "install", version: "<script>", macos: "15" })).status,
	).toBe(400);
	expect((await post("/hello", { event: "install", version: "0.8.1", macos: "x" })).status).toBe(
		400,
	);
	expect((await post("/feedback", { ok: "oui", version: "0.8.1" })).status).toBe(400);
	expect((await post("/hello", "a".repeat(600))).status).toBe(413);
	expect((await SELF.fetch("https://diag.dormernotch.com/hello")).status).toBe(405);
});

it("ne montre les statistiques qu'avec la clé", async () => {
	expect((await SELF.fetch("https://diag.dormernotch.com/stats")).status).toBe(401);
	expect(
		(
			await SELF.fetch("https://diag.dormernotch.com/stats", {
				headers: { Authorization: "Bearer faux" },
			})
		).status,
	).toBe(401);
	await post("/hello", { event: "install", version: "0.8.1", macos: "15.2" });
	const res = await SELF.fetch("https://diag.dormernotch.com/stats", {
		headers: { Authorization: "Bearer test-stats-key" },
	});
	expect(res.status).toBe(200);
	const body = (await res.json()) as { totals: Record<string, number> };
	expect(body.totals.install).toBeGreaterThanOrEqual(1);
});

// ── Réponses aux rapports ──────────────────────────────────────────────────────────────────

const REPO = "Zerdoxy741/dormer-diagnostics";
const MARK = "<!-- dormer-user -->";
const jpeg = (extra = 8) => ({
	type: "image/jpeg",
	data: btoa(
		String.fromCharCode(
			0xff,
			0xd8,
			0xff,
			0xe0,
			0,
			0x10,
			0x4a,
			0x46,
			0x49,
			0x46,
			0,
			1,
			...Array(extra).fill(7),
		),
	),
});
const png = () => ({
	type: "image/png",
	data: btoa(String.fromCharCode(0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3, 4, 5, 6)),
});

type Call = { method: string; url: string; headers: Headers; body: string };
/// Simule GitHub : `route(call)` renvoie la réponse (ou undefined = 404) ; tous les appels sont notés.
function github(route: (c: Call) => Response | undefined): Call[] {
	const calls: Call[] = [];
	vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
		const r = new Request(input, init);
		const c = { method: r.method, url: r.url, headers: r.headers, body: await r.text() };
		calls.push(c);
		return route(c) ?? new Response("{}", { status: 404 });
	});
	return calls;
}
const ok = (data: unknown, status = 200) =>
	new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

async function newThread(issue = 12): Promise<string> {
	github(() => ok({ number: issue }, 201));
	const res = await send({ ...good, replies: true });
	const out = (await res.json()) as { number: number; token: string };
	vi.restoreAllMocks();
	expect(out.number).toBe(issue);
	return out.token;
}

const get = (path: string, token?: string, headers: Record<string, string> = {}) =>
	SELF.fetch(`https://diag.dormernotch.com${path}`, {
		headers: {
			"User-Agent": "Dormer/1.2",
			"CF-Connecting-IP": crypto.randomUUID(),
			...(token ? { Authorization: `Bearer ${token}` } : {}),
			...headers,
		},
	});

const comment = (
	id: number,
	body: string,
	o: { owner?: boolean; login?: string; html?: string } = {},
) => ({
	id,
	body,
	body_html: o.html ?? "",
	created_at: "2026-12-17T14:10:00Z",
	author_association: o.owner === false ? "NONE" : "OWNER",
	user: { login: o.login ?? (o.owner === false ? "intrus" : "Zerdoxy741") },
	issue_url: `https://api.github.com/repos/${REPO}/issues/12`,
});

it("range les images dans le dépôt et renvoie un code quand on veut des réponses", async () => {
	const calls = github(() => ok({ number: 12 }, 201));
	const res = await send({ ...good, images: [jpeg(), png()], replies: true });
	expect(res.status).toBe(201);
	const out = (await res.json()) as { number: number; token: string };
	expect(out.number).toBe(12);
	expect(out.token).toMatch(/^[0-9a-f]{64}$/);
	expect(calls.map((c) => c.method)).toEqual(["PUT", "PUT", "POST"]);
	expect(calls[0].url).toMatch(new RegExp(`/repos/${REPO}/contents/images/[0-9a-f-]{36}/1\\.jpg$`));
	expect(calls[1].url).toMatch(/\/2\.png$/);
	const issue = JSON.parse(calls[2].body) as { body: string };
	expect(issue.body).toContain("### Captures");
	expect(issue.body).toContain("![capture 2](");
	// la clé n'est jamais dans la réponse, et seule l'empreinte du code est gardée
	expect(JSON.stringify(out)).not.toContain("Bearer");
	const { env } = await import("cloudflare:workers");
	const { results } = await env.STATS.prepare("SELECT token_hash FROM threads").all<{
		token_hash: string;
	}>();
	expect(results.some((r) => r.token_hash === out.token)).toBe(false);
	expect(results.some((r) => /^[0-9a-f]{64}$/.test(r.token_hash))).toBe(true);
});

it("un envoi refusé en route n'oublie aucune image dans le dépôt", async () => {
	const stored = (c: { url: string }) => {
		const dir = /contents\/(images\/[0-9a-f-]{36})$/.exec(c.url)?.[1];
		return dir ? ok([{ path: `${dir}/1.jpg`, sha: "s1" }]) : undefined;
	};
	// Deuxième image refusée : la première est effacée, aucun ticket n'est créé
	let puts = 0;
	const half = github((c) => {
		if (c.method === "PUT") return ++puts === 1 ? ok({}, 201) : ok({}, 500);
		if (c.method === "GET") return stored(c);
		return ok({}, 200);
	});
	expect((await send({ ...good, images: [jpeg(), png()] })).status).toBe(502);
	expect(half.map((c) => c.method)).toEqual(["PUT", "PUT", "GET", "DELETE"]);
	expect(half[3].url).toMatch(/\/contents\/images\/[0-9a-f-]{36}\/1\.jpg$/);
	vi.restoreAllMocks();
	// Ticket refusé : ses images sont effacées
	const refused = github((c) => {
		if (c.method === "PUT") return ok({}, 201);
		if (c.method === "GET") return stored(c);
		return c.method === "POST" ? ok({}, 503) : ok({}, 200);
	});
	expect((await send({ ...good, images: [jpeg()] })).status).toBe(502);
	expect(refused.map((c) => c.method)).toEqual(["PUT", "POST", "GET", "DELETE"]);
});

it("sans replies, pas de code ; images refusées avant tout appel à GitHub", async () => {
	const calls = github(() => ok({ number: 5 }, 201));
	expect(await (await send(good)).json()).toEqual({ number: 5 });
	expect(calls).toHaveLength(1);
	calls.length = 0;
	expect((await send({ ...good, images: Array(11).fill(png()) })).status).toBe(413);
	expect((await send({ ...good, images: [{ type: "image/gif", data: png().data }] })).status).toBe(
		400,
	);
	expect((await send({ ...good, images: [{ type: "image/png", data: jpeg().data }] })).status).toBe(
		400,
	);
	expect(
		(await send({ ...good, images: [{ type: "image/png", data: "pas du base64!!" }] })).status,
	).toBe(400);
	const big = { type: "image/jpeg", data: jpeg().data.slice(0, 16) + "A".repeat(2_100_000) };
	expect((await send({ ...good, images: [big] })).status).toBe(413);
	expect(calls).toHaveLength(0);
});

it("GET /replies : seulement Dormer et l'utilisateur, texte nettoyé", async () => {
	const token = await newThread();
	const html =
		'<p>Voilà</p><img src="https://private-user-images.githubusercontent.com/1/a.png?jwt=x&amp;y=1">';
	const calls = github((c) => {
		if (c.url.endsWith("/issues/12")) return ok({ state: "open", title: "t" });
		if (c.url.includes("/issues/12/comments"))
			return ok([
				comment(
					1,
					"Merci pour ton rapport !\n\n![image](https://github.com/user-attachments/assets/a)",
					{ html },
				),
				comment(
					2,
					`${MARK}\nÇa marche\n\n### Captures\n\n![capture 1](https://github.com/x/y/blob/main/images/a/1.jpg?raw=true)`,
					{
						owner: true,
					},
				),
				comment(3, "je suis un intrus", { owner: false }),
				comment(4, "faux propriétaire", { login: "quelquun-d-autre" }),
			]);
	});
	const res = await get("/replies", token);
	expect(res.status).toBe(200);
	const out = (await res.json()) as {
		number: number;
		messages: { id: number; from: string; body: string; images: number }[];
	};
	expect(out.number).toBe(12);
	expect(out.messages.map((m) => [m.id, m.from])).toEqual([
		[1, "dormer"],
		[2, "user"],
	]);
	expect(out.messages[0]).toMatchObject({ body: "Merci pour ton rapport !", images: 1 });
	expect(out.messages[1]).toMatchObject({ body: "Ça marche", images: 0 });
	expect(JSON.stringify(out)).not.toContain(MARK);
	const list = calls.find((c) => c.url.includes("/comments"))!;
	expect(list.headers.get("Accept")).toBe("application/vnd.github.full+json");
});

it("GET /replies : code inconnu ou ticket effacé", async () => {
	const spy = vi.spyOn(globalThis, "fetch");
	expect((await get("/replies")).status).toBe(401);
	expect((await get("/replies", "a".repeat(64))).status).toBe(401);
	expect((await get("/replies", "pas-un-code")).status).toBe(401);
	expect((await get("/replies", undefined, { "User-Agent": "curl/8" })).status).toBe(403);
	expect(spy).not.toHaveBeenCalled();
	spy.mockRestore();
	const token = await newThread();
	github(() => ok({ state: "closed", title: "[effacé]" }));
	expect((await get("/replies", token)).status).toBe(410);
	vi.restoreAllMocks();
	github(() => undefined);
	expect((await get("/replies", token)).status).toBe(410);
});

it("ticket fermé : la dernière réponse et son image se lisent, mais on n'y écrit plus", async () => {
	const token = await newThread();
	const signed = "https://private-user-images.githubusercontent.com/1/a.png?jwt=abc";
	const last = comment(8, "Corrigé, je ferme.", { html: `<img src="${signed}">` });
	const calls = github((c) => {
		if (c.url.endsWith("/issues/12")) return ok({ state: "closed", title: "t" });
		if (c.url.includes("/issues/12/comments")) return ok([last]);
		if (c.url.endsWith("/issues/comments/8")) return ok(last);
		if (c.url === signed)
			return new Response("PNGDATA", { headers: { "Content-Type": "image/png" } });
	});
	const res = await get("/replies", token);
	expect(res.status).toBe(200);
	// Même forme que pour un ticket ouvert : c'est ce que lit la 1.1.1
	expect(await res.json()).toEqual({
		number: 12,
		messages: [
			{
				id: 8,
				from: "dormer",
				body: "Corrigé, je ferme.",
				created: "2026-12-17T14:10:00Z",
				images: 1,
			},
		],
	});
	const image = await get("/replies/image?comment=8&n=0", token);
	expect(image.status).toBe(200);
	await image.arrayBuffer();
	expect((await reply(token, { body: "encore moi" })).status).toBe(410);
	expect(calls.some((c) => c.method !== "GET")).toBe(false);
});

it("le code n'a pas pu être gardé : le ticket créé est annoncé, sans code, pour ne pas être renvoyé", async () => {
	const { env } = await import("cloudflare:workers");
	await newThread(13); // la table existe
	vi.spyOn(env.STATS, "prepare").mockImplementation(() => {
		throw new Error("D1");
	});
	const calls = github(() => ok({ number: 14 }, 201));
	const res = await send({ ...good, replies: true });
	expect(res.status).toBe(201);
	expect(await res.json()).toEqual({ number: 14 });
	expect(calls.filter((c) => c.url.endsWith("/issues"))).toHaveLength(1);
});

it("GET /replies/image : renvoie la n-ième image signée, jamais celle d'un tiers", async () => {
	const token = await newThread();
	const signed = "https://private-user-images.githubusercontent.com/1/a.png?jwt=abc";
	const html = `<img src="https://private-user-images.githubusercontent.com/1/zero.png?jwt=0"><img src="${signed.replace("&", "&amp;")}">`;
	const calls = github((c) => {
		if (c.url.endsWith("/issues/12")) return ok({ state: "open", title: "t" });
		if (c.url.endsWith("/issues/comments/1")) return ok(comment(1, "salut", { html }));
		if (c.url.endsWith("/issues/comments/3"))
			return ok(comment(3, "intrus", { owner: false, html }));
		if (c.url.endsWith("/issues/comments/9"))
			return ok({
				...comment(9, "ailleurs", { html }),
				issue_url: `https://api.github.com/repos/${REPO}/issues/99`,
			});
		if (c.url === signed)
			return new Response("PNGDATA", { headers: { "Content-Type": "image/png" } });
	});
	const res = await get("/replies/image?comment=1&n=1", token);
	expect(res.status).toBe(200);
	expect(res.headers.get("Content-Type")).toBe("image/png");
	expect(res.headers.get("Cache-Control")).toBe("private, max-age=86400");
	expect(await res.text()).toBe("PNGDATA");
	const reread = calls.find((c) => c.url.endsWith("/issues/comments/1"))!;
	expect(reread.headers.get("Accept")).toBe("application/vnd.github.full+json");
	// l'image signée est téléchargée sans la clé GitHub
	expect(calls.find((c) => c.url === signed)!.headers.get("Authorization")).toBeNull();
	expect((await get("/replies/image?comment=1&n=5", token)).status).toBe(404);
	expect((await get("/replies/image?comment=3&n=0", token)).status).toBe(404);
	expect((await get("/replies/image?comment=9&n=0", token)).status).toBe(404);
	expect((await get("/replies/image?comment=1&n=x", token)).status).toBe(404);
	expect((await get("/replies/image?comment=1&n=0")).status).toBe(401);
});

it("GET /replies/image : une image rangée par le Worker passe par l'API du contenu", async () => {
	const token = await newThread();
	const dir = "11111111-2222-3333-4444-555555555555";
	const html = `<img src="https://github.com/${REPO}/blob/main/images/${dir}/1.jpg?raw=true">`;
	const calls = github((c) => {
		if (c.url.endsWith("/issues/12")) return ok({ state: "open", title: "t" });
		if (c.url.endsWith("/issues/comments/2")) return ok(comment(2, `${MARK}\nhop`, { html }));
		if (c.url.includes(`/contents/images/${dir}/1.jpg`))
			return new Response("JPEG", { headers: { "Content-Type": "application/octet-stream" } });
	});
	const res = await get("/replies/image?comment=2&n=0", token);
	expect(res.status).toBe(200);
	expect(res.headers.get("Content-Type")).toBe("image/jpeg");
	expect(calls.at(-1)!.headers.get("Accept")).toBe("application/vnd.github.raw+json");
	// une adresse hors de GitHub n'est jamais téléchargée
	vi.restoreAllMocks();
	const evil = github((c) => {
		if (c.url.endsWith("/issues/12")) return ok({ state: "open", title: "t" });
		if (c.url.endsWith("/issues/comments/2"))
			return ok(comment(2, `${MARK}\nhop`, { html: '<img src="https://evil.example/x.png">' }));
	});
	expect((await get("/replies/image?comment=2&n=0", token)).status).toBe(404);
	expect(evil.some((c) => c.url.includes("evil.example"))).toBe(false);
});

const reply = (token: string | undefined, body: unknown) =>
	SELF.fetch("https://diag.dormernotch.com/replies", {
		method: "POST",
		headers: {
			"User-Agent": "Dormer/1.2",
			"CF-Connecting-IP": crypto.randomUUID(),
			...(token ? { Authorization: `Bearer ${token}` } : {}),
		},
		body: JSON.stringify(body),
	});

it("POST /replies : commentaire marqué, images rangées, id renvoyé", async () => {
	const token = await newThread();
	const calls = github((c) => {
		if (c.method === "GET" && c.url.endsWith("/issues/12"))
			return ok({ state: "open", title: "t" });
		if (c.method === "PUT") return ok({}, 201);
		if (c.method === "POST" && c.url.endsWith("/issues/12/comments")) return ok({ id: 777 }, 201);
	});
	const res = await reply(token, { body: "Ça marche, merci !", images: [png()] });
	expect(res.status).toBe(201);
	expect(await res.json()).toEqual({ id: 777 });
	const posted = JSON.parse(calls.find((c) => c.url.endsWith("/comments"))!.body) as {
		body: string;
	};
	expect(posted.body.startsWith(`${MARK}\nÇa marche, merci !`)).toBe(true);
	expect(posted.body).toContain("### Captures");
	expect(calls.some((c) => c.method === "PUT" && /\/1\.png$/.test(c.url))).toBe(true);
});

it("POST /replies : refuse les textes et images invalides, les codes inconnus", async () => {
	const token = await newThread();
	const calls = github((c) =>
		c.url.endsWith("/issues/12") ? ok({ state: "open", title: "t" }) : undefined,
	);
	expect((await reply(token, { body: "   " })).status).toBe(400);
	expect((await reply(token, { body: "a".repeat(5001) })).status).toBe(413);
	expect((await reply(token, { body: "x", images: Array(11).fill(png()) })).status).toBe(413);
	expect(
		(await reply(token, { body: "x", images: [{ type: "image/webp", data: png().data }] })).status,
	).toBe(400);
	expect((await reply("b".repeat(64), { body: "x" })).status).toBe(401);
	expect((await reply(undefined, { body: "x" })).status).toBe(401);
	expect(calls.some((c) => c.method !== "GET")).toBe(false);
});

it("la purge efface aussi les images des tickets effacés et leurs codes", async () => {
	const token = await newThread(31);
	const dir = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";
	const dir2 = "99999999-bbbb-cccc-dddd-eeeeeeeeeeee";
	const calls = github((c) => {
		if (c.url.includes("/search/issues"))
			return ok({
				items: [
					{
						number: 31,
						node_id: "N31",
						body: `### Captures\n![c](https://github.com/${REPO}/blob/main/images/${dir}/1.jpg?raw=true)`,
					},
				],
			});
		if (c.url.includes("/issues/31/comments"))
			return ok([
				{
					body: `${MARK}\n![c](https://github.com/${REPO}/blob/main/images/${dir2}/1.png?raw=true)`,
				},
			]);
		if (c.method === "GET" && c.url.includes("/contents/images/"))
			return ok([{ path: `images/x/1.jpg`, sha: "sha1" }]);
		if (c.url.endsWith("/graphql")) return ok({ data: {} });
		if (c.method === "DELETE") return ok({});
	});
	const { default: worker } = await import("../src/index.ts");
	const waits: Promise<unknown>[] = [];
	await worker.scheduled!(
		{} as never,
		{} as never,
		{ waitUntil: (p: Promise<unknown>) => waits.push(p) } as never,
	);
	await Promise.all(waits);
	const deletes = calls.filter((c) => c.method === "DELETE");
	expect(deletes).toHaveLength(2);
	expect(JSON.parse(deletes[0].body)).toMatchObject({ sha: "sha1" });
	expect(calls.some((c) => c.url.includes(`/contents/images/${dir}`))).toBe(true);
	expect(calls.some((c) => c.url.includes(`/contents/images/${dir2}`))).toBe(true);
	const { env } = await import("cloudflare:workers");
	const left = await env.STATS.prepare("SELECT 1 FROM threads WHERE issue = 31").first();
	expect(left).toBeNull();
	vi.restoreAllMocks();
	github(() => undefined);
	expect(token).toMatch(/^[0-9a-f]{64}$/);
});

it("la purge saute les tickets déjà effacés et continue plus loin", async () => {
	const erased = Array.from({ length: 100 }, (_, i) => ({
		number: 1000 + i,
		node_id: `E${i}`,
		title: "[effacé]",
		body: "Diagnostic effacé après un an.",
	}));
	const calls = github((c) => {
		const url = new URL(c.url);
		if (url.pathname === "/search/issues")
			return ok({
				items:
					url.searchParams.get("page") === "1"
						? erased
						: [{ number: 41, node_id: "N41", title: "[D-1] Texte [effacé] ?", body: "vieux" }],
			});
		if (c.url.includes("/issues/41/comments")) return ok([]);
		// La clé ne peut pas supprimer : le contenu est effacé
		if (c.url.endsWith("/graphql")) return ok({ errors: [{ message: "interdit" }] });
		if (c.method === "PATCH") return ok({});
	});
	const { default: worker } = await import("../src/index.ts");
	const waits: Promise<unknown>[] = [];
	await worker.scheduled!(
		{} as never,
		{} as never,
		{ waitUntil: (p: Promise<unknown>) => waits.push(p) } as never,
	);
	await Promise.all(waits);
	const patches = calls.filter((c) => c.method === "PATCH");
	expect(patches.map((c) => c.url)).toEqual([`https://api.github.com/repos/${REPO}/issues/41`]);
	expect(JSON.parse(patches[0].body)).toMatchObject({ title: "[effacé]", state: "closed" });
	expect(calls.filter((c) => c.url.includes("/search/issues"))).toHaveLength(2);
});
