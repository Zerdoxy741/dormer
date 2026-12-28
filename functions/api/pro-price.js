// Prix de Dormer Pro pour la page Réglages › Dormer Pro de l'app (Cloudflare Pages Function : GET /api/pro-price?currency=EUR).
// Le prix suit Polar sans nouvelle version de l'app : l'app lit cette adresse au plus une fois par jour
// et n'affiche aucun prix sans réponse 200 valide.
// La clé Polar reste ici, côté serveur : variable secrète POLAR_PRICE_TOKEN du projet Pages
// (jeton d'organisation Polar avec les permissions products:read et discounts:read). Réponse gardée 1 h en cache.
//
// Réponse : {"currency":"EUR","amount":19.99,"offer":14.99,"code":"NEWYEAR","offerUntil":"2027-01-02"}
//   amount      prix du produit Dormer dans cette monnaie
//   offer       prix avec le code de l'offre (OFFER_CODE), seulement quand il est actif (dates, nombre d'utilisations, produit)
//   code        nom du code, que l'app affiche (elle écrit LAUNCH quand il manque)
//   offerUntil  dernier jour du code (heure de Paris), seulement s'il a une date de fin
const PRODUCT_ID = "b7c81bb9-b807-46da-b618-b20a12aea518"; // Dormer, voir data/prices.json
const OFFER_CODE = "NEWYEAR"; // le même que data/offer.json ; à changer à chaque nouvelle offre
const CURRENCIES = ["EUR", "USD", "CHF"];
const POLAR = "https://api.polar.sh/v1";
// Version de l'API figée : sans elle, Polar passe à la suivante tout seul (2027-01 le 11/01/2027).
const POLAR_VERSION = "2026-10";

const reply = (body, status, maxAge) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "cache-control": `public, max-age=${maxAge}` },
  });

async function polar(path, token) {
  const r = await fetch(`${POLAR}${path}`, {
    headers: { authorization: `Bearer ${token}`, accept: "application/json", "polar-version": POLAR_VERSION },
  });
  if (!r.ok) throw new Error(`polar ${r.status}`);
  return r.json();
}

// Polar ne cherche pas un code par son nom : on parcourt les codes de l'organisation (quelques pages au plus).
async function findDiscount(code, token) {
  for (let page = 1; page <= 5; page++) {
    const d = await polar(`/discounts/?limit=100&page=${page}`, token);
    const hit = (d.items ?? []).find((x) => (x.code ?? "").toUpperCase() === code);
    if (hit) return hit;
    if (page >= (d.pagination?.max_page ?? 1)) return null;
  }
  return null;
}

// Prix réduit en centimes, ou null si le code ne s'applique pas à cette monnaie.
function discounted(cents, d, cur) {
  if (d.type === "percentage") return Math.round((cents * (10000 - (d.basis_points ?? 0))) / 10000);
  const off = d.amounts?.[cur] ?? ((d.currency ?? "").toLowerCase() === cur ? d.amount : undefined);
  return Number.isInteger(off) ? cents - off : null;
}

const parisDay = (ms) => new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" }).format(new Date(ms));

export async function onRequestGet({ request, env, waitUntil }) {
  const currency = (new URL(request.url).searchParams.get("currency") ?? "EUR").toUpperCase();
  if (!CURRENCIES.includes(currency)) return reply({ error: "unsupported currency" }, 400, 3600);
  const cache = caches.default;
  const key = new Request(new URL(`/api/pro-price?currency=${currency}`, request.url).toString());
  const hit = await cache.match(key);
  if (hit) return hit;
  if (!env.POLAR_PRICE_TOKEN) return reply({ error: "not configured" }, 503, 60);

  const cur = currency.toLowerCase();
  let product, launch;
  try {
    [product, launch] = await Promise.all([
      polar(`/products/${PRODUCT_ID}`, env.POLAR_PRICE_TOKEN),
      findDiscount(OFFER_CODE, env.POLAR_PRICE_TOKEN),
    ]);
  } catch (e) {
    console.error(e.message); // le détail reste dans les journaux de Cloudflare
    return reply({ error: "unavailable" }, 502, 30);
  }

  const price = (product.prices ?? []).find(
    (p) => p.amount_type === "fixed" && !p.is_archived && (p.price_currency ?? "").toLowerCase() === cur
  );
  if (!price || !Number.isInteger(price.price_amount)) return reply({ error: `no ${currency} price` }, 404, 3600);
  const body = { currency, amount: price.price_amount / 100 };

  const now = Date.now();
  const active =
    launch &&
    (!launch.starts_at || Date.parse(launch.starts_at) <= now) &&
    (!launch.ends_at || Date.parse(launch.ends_at) > now) &&
    (launch.max_redemptions == null || (launch.redemptions_count ?? 0) < launch.max_redemptions) &&
    (!launch.products?.length || launch.products.some((p) => p.id === PRODUCT_ID));
  if (active) {
    const cents = discounted(price.price_amount, launch, cur);
    if (cents != null && cents >= 0 && cents < price.price_amount) {
      body.offer = cents / 100;
      body.code = OFFER_CODE;
      // Le code peut s'éteindre le matin suivant (fin du dernier jour en Californie) : 12 h plus tôt, on est le dernier jour annoncé.
      if (launch.ends_at) body.offerUntil = parisDay(Date.parse(launch.ends_at) - 12 * 3600e3);
    }
  }

  const res = reply(body, 200, 3600);
  waitUntil(cache.put(key, res.clone()));
  return res;
}
