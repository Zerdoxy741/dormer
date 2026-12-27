// Affiche les prix de Dormer dans la monnaie du visiteur, sur toutes les pages. Les pages sont écrites en euros
// (en dollars pour la colonne Dormer du comparatif) ; sans réponse du serveur, elles restent telles quelles.
// Seuls les montants de Dormer (19,99, 14,99 de l'offre en cours et le 0 de la version gratuite) sont touchés : ceux des autres apps
// sont leurs vrais prix et ne sont pas convertis.
(function () {
  var PRICE = /(?<![\d.,])(?:(€|\$)\s?((?:19|14)[.,]99)|((?:19|14)[.,]99)(\s?)(€|\$|ユーロ|欧元|يورو))(?!\d)/g;
  var FREE = /(?<![\d.,]\s?)(?:€\s?0(?![\d.,])|0(\s?)€)/g;
  fetch('/api/currency').then(function (r) { return r.ok ? r.json() : null }).then(function (c) {
    if (!c) return;
    if (!c.taxIncluded) document.querySelectorAll('.amount .vat').forEach(function (e) { e.remove() });
    var sym = { EUR: '€', USD: '$', CHF: 'CHF' }[c.currency];
    if (!sym) return;
    var before = function (a) { return sym === 'CHF' ? 'CHF ' + a : sym + a };
    var walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), n;
    while ((n = walk.nextNode())) {
      if (/^(SCRIPT|STYLE)$/.test(n.parentNode.nodeName)) continue;
      var s = n.nodeValue.replace(PRICE, function (m, pre, a, b, space, post) {
        if (sym === '€' && pre !== '$' && post !== '$') return m;
        return pre ? before(a) : b + (space || (sym === 'CHF' ? ' ' : '')) + sym;
      });
      if (sym !== '€') s = s.replace(FREE, function (m, space) {
        return m.charAt(0) === '€' ? before('0') : '0' + (space || ' ') + sym;
      });
      if (s !== n.nodeValue) n.nodeValue = s;
    }
  }).catch(function () {});
})();
