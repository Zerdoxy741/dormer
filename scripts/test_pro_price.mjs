// Test local de functions/api/pro-price.js, sans réseau ni jeton : faux Polar, faux cache Cloudflare.
// node scripts/test_pro_price.mjs
import assert from "node:assert/strict";
import { onRequestGet } from "../functions/api/pro-price.js";

const PRODUCT = "b7c81bb9-b807-46da-b618-b20a12aea518";
const day = 86400000;
Date.now = () => Date.parse("2026-12-20T12:00:00Z"); // date fixe : les codes d'essai finissent le 22/12/2026
const iso = (ms) => new Date(ms).toISOString();

const product = {
  id: PRODUCT,
  prices: [
    { amount_type: "fixed", price_currency: "eur", price_amount: 1299, is_archived: true },
    { amount_type: "fixed", price_currency: "eur", price_amount: 1599, is_archived: false },
    { amount_type: "fixed", price_currency: "usd", price_amount: 1799, is_archived: false },
  ],
};
const launch = (extra = {}) => ({
  code: "NEWYEAR", type: "fixed", amount: 600, currency: "eur", amounts: { eur: 600, usd: 700 },
  starts_at: iso(Date.now() - day), ends_at: "2026-12-22T23:00:00Z", // minuit à Paris le 23 : dernier jour le 22
  max_redemptions: null, redemptions_count: 3, products: [{ id: PRODUCT }], ...extra,
});

let polar, calls;
globalThis.fetch = async (url, init) => {
  calls.push(url);
  assert.equal(init.headers.authorization, "Bearer test-token");
  assert.equal(init.headers["polar-version"], "2026-10");
  return polar(url);
};
const json = (body, status = 200) => new Response(JSON.stringify(body), { status });
function fakePolar({ discounts = [launch()], productStatus = 200, pages = 1 } = {}) {
  return (url) => {
    if (url.includes("/products/")) return productStatus === 200 ? json(product) : json({}, productStatus);
    const page = Number(new URL(url).searchParams.get("page"));
    const items = page === pages ? discounts : [{ code: "OTHER", type: "percentage", basis_points: 1000 }];
    return json({ items, pagination: { total_count: items.length, max_page: pages } });
  };
}

async function get(query, { env = { POLAR_PRICE_TOKEN: "test-token" }, ...opts } = {}) {
  const store = new Map();
  globalThis.caches = { default: { match: async (k) => store.get(k.url)?.clone(), put: async (k, r) => store.set(k.url, r) } };
  polar = fakePolar(opts);
  calls = [];
  const pending = [];
  const ctx = { request: new Request(`https://dormernotch.com/api/pro-price${query}`), env, waitUntil: (p) => pending.push(p) };
  const res = await onRequestGet(ctx);
  await Promise.all(pending);
  const body = await res.json();
  return { res, body, store, ctx };
}

const cases = {
  "EUR avec le code NEWYEAR actif": async () => {
    const { res, body } = await get("?currency=EUR");
    assert.equal(res.status, 200);
    assert.deepEqual(body, { currency: "EUR", amount: 15.99, offer: 9.99, code: "NEWYEAR", offerUntil: "2026-12-22" });
    assert.equal(res.headers.get("cache-control"), "public, max-age=3600");
  },
  "USD : montant du code en dollars": async () => {
    assert.deepEqual((await get("?currency=usd")).body, { currency: "USD", amount: 17.99, offer: 10.99, code: "NEWYEAR", offerUntil: "2026-12-22" });
  },
  "sans paramètre : EUR": async () => assert.equal((await get("")).body.currency, "EUR"),
  "CHF sans prix dans Polar : 404": async () => assert.equal((await get("?currency=CHF")).res.status, 404),
  "monnaie inconnue : 400": async () => assert.equal((await get("?currency=GBP")).res.status, 400),
  "code éteint le lendemain matin : le dernier jour annoncé reste la veille": async () => {
    assert.equal((await get("", { discounts: [launch({ ends_at: "2027-01-03T08:00:00Z" })] })).body.offerUntil, "2027-01-02");
  },
  "code pas encore commencé : pas d'offre": async () => {
    assert.deepEqual((await get("", { discounts: [launch({ starts_at: iso(Date.now() + day) })] })).body, { currency: "EUR", amount: 15.99 });
  },
  "code fini : pas d'offre": async () => {
    assert.deepEqual((await get("", { discounts: [launch({ ends_at: iso(Date.now() - 1000) })] })).body, { currency: "EUR", amount: 15.99 });
  },
  "code épuisé : pas d'offre": async () => {
    assert.equal((await get("", { discounts: [launch({ max_redemptions: 3 })] })).body.offer, undefined);
  },
  "code réservé à un autre produit : pas d'offre": async () => {
    assert.equal((await get("", { discounts: [launch({ products: [{ id: "autre" }] })] })).body.offer, undefined);
  },
  "pas de code NEWYEAR : pas d'offre": async () => assert.equal((await get("", { discounts: [] })).body.offer, undefined),
  "code sans montant pour cette monnaie : pas d'offre": async () => {
    assert.equal((await get("?currency=USD", { discounts: [launch({ amounts: { eur: 600 } })] })).body.offer, undefined);
  },
  "ancien format (amount + currency) et code en minuscules": async () => {
    const d = launch({ code: "newyear", amounts: undefined });
    assert.equal((await get("", { discounts: [d] })).body.offer, 9.99);
  },
  "code en pourcentage, sans date de fin": async () => {
    const d = launch({ type: "percentage", basis_points: 2500, amounts: undefined, ends_at: null });
    assert.deepEqual((await get("", { discounts: [d] })).body, { currency: "EUR", amount: 15.99, offer: 11.99, code: "NEWYEAR" });
  },
  "code trouvé en page 2": async () => assert.equal((await get("", { pages: 2 })).body.offer, 9.99),
  "sans jeton : 503": async () => {
    const { res, body } = await get("", { env: {} });
    assert.equal(res.status, 503);
    assert.deepEqual(body, { error: "not configured" });
  },
  "Polar en erreur : 502, rien en cache": async () => {
    const { res, body, store } = await get("", { productStatus: 401 });
    assert.equal(res.status, 502);
    assert.deepEqual(body, { error: "polar 401" });
    assert.equal(store.size, 0);
  },
  "Polar injoignable : 502": async () => {
    polar = () => { throw new TypeError("fetch failed"); };
    const ctx = { request: new Request("https://dormernotch.com/api/pro-price"), env: { POLAR_PRICE_TOKEN: "test-token" }, waitUntil() {} };
    globalThis.caches = { default: { match: async () => undefined, put: async () => {} } };
    const r = await onRequestGet(ctx);
    assert.equal(r.status, 502);
    assert.deepEqual(await r.json(), { error: "polar unreachable" });
  },
  "deuxième appel servi par le cache, une clé par monnaie": async () => {
    const { store, ctx } = await get("?currency=EUR");
    assert.deepEqual([...store.keys()], ["https://dormernotch.com/api/pro-price?currency=EUR"]);
    calls = [];
    const again = await onRequestGet(ctx);
    assert.equal(calls.length, 0);
    assert.equal((await again.json()).offer, 9.99);
  },
};

let failed = 0;
for (const [name, run] of Object.entries(cases)) {
  try { await run(); console.log(`ok    ${name}`); }
  catch (e) { failed++; console.log(`ÉCHEC ${name}\n      ${e.message}`); }
}
console.log(failed ? `${failed} échec(s)` : `${Object.keys(cases).length} cas, tout passe`);
process.exit(failed ? 1 : 0);
