// GET /api/currency : monnaie à afficher sur le site, d'après le pays du visiteur (Cloudflare).
// Même règle que la page de paiement Polar : le produit a un prix en EUR, USD et CHF (même chiffre),
// et tous les autres pays retombent sur l'euro. taxIncluded : faux là où Polar ajoute la taxe au paiement.
const USD = ["US", "PR", "GU", "VI", "AS", "MP"];
const CHF = ["CH", "LI"];

export function onRequestGet({ request }) {
  const country = request.cf?.country ?? "";
  const currency = USD.includes(country) ? "USD" : CHF.includes(country) ? "CHF" : "EUR";
  const taxIncluded = !["US", "CA"].includes(country);
  return new Response(JSON.stringify({ currency, taxIncluded }), {
    headers: { "content-type": "application/json", "cache-control": "private, no-store" },
  });
}
