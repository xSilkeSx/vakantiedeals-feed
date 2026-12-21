/* Uitgaande links: alleen echte klikken tellen bij de reisaanbieder.
   Aanleiding: bericht van Corendon / By June (21-12-2026): geen clicks van crawlers, browsers die links alvast
   inladen (prefetch) en link-previews in apps.

   Hoe het werkt:
   - In de pagina staat bij een deal alleen de gewone link naar de aanbieder (bijv. https://www.corendon.nl/...).
     De affiliate-link staat in data-vvj-uit. Crawlers, prefetch en wie de link kopieert (en in WhatsApp plakt)
     krijgen dus nooit de affiliate-link te zien.
   - Pas bij een echte klik van een bezoeker (muis, vinger, Enter, middelklik, Ctrl/Cmd-klik) wordt de link heel even
     de affiliate-link, zodat de klik wel meetelt. Klikken van scripts (isTrusted = false), headless browsers en
     bekende bots tellen niet mee. Rechtsklik / lang indrukken doet niets: dan kopieert iemand de gewone link.
   - Losse affiliate-links die nog ergens in de pagina staan (bijv. door de zoekbalk of een JouwWeb-blok) worden
     direct omgezet naar dit systeem, zodra ze in de pagina verschijnen.
   - Gewone links naar Corendon, By June, Stip Reizen en GoFun gaan bij een echte klik via de affiliate-link. Gewone
     links naar de homepage van de andere aanbieders uit de footer (THUIS) ook. Zo kan de footer gewone links bevatten
     en telt de klik toch.

   Gebruik: <script src="https://xsilkesx.github.io/vakantiedeals-feed/uitlink.js"></script> (mag vaker op een pagina
   staan; deals-blok.js en deal-van-de-dag.js laden hem zelf). Andere scripts kunnen window.vvjUit.attr(link)
   gebruiken om ' href="..." data-vvj-uit="..."' te maken. */
(function(){
  if (window.vvjUit) return;

  /* Daisycon (ds1.nl, lt45.net, ...): het domein hoort bij het programma (si=), de link geeft alleen het pad (dl=). */
  var DAISYCON = {'2916': 'https://www.prijsvrij.nl/', '7805': 'https://www.vakantiediscounter.nl/', '19222': 'https://www.vialuxury.nl/',
    '7887': 'https://www.bebsy.nl/', '951': 'https://www.suntip.nl/', '11172': 'https://www.tix.nl/', '10764': 'https://www.cruisereizen.nl/'};
  /* TradeTracker (tc.tradetracker.net): het domein hoort bij de campagne (c=), de link geeft soms alleen een pad (u=/). */
  var TRADETRACKER = {'20132': 'https://www.landal.nl', '14392': 'https://www.trivago.nl', '32870': 'https://www.belvilla.nl',
    '35596': 'https://www.zoover.nl'};
  /* Commission Junction (dpbolvw.net e.d.): het domein hoort bij de link zelf. */
  var CJ = {'/click-101099121-15231602': 'https://www.booking.com/'};
  /* Gewone link naar de homepage van deze sites (bijv. in de footer) -> bij een echte klik deze affiliate-link.
     Dit zijn precies de links die in de footer stonden (21-12-2026). */
  var THUIS = {
    'booking.com': 'https://www.dpbolvw.net/click-101099121-15231602',
    'vakantiediscounter.nl': 'https://ds1.nl/c/?si=7805&li=1362777&wi=22848&ws=&co=no',
    'trivago.nl': 'https://tc.tradetracker.net/?c=14392&m=12&a=466779&r=&u=%2F',
    'getyourguide.nl': 'https://www.getyourguide.nl?partner_id=IAI2SQI&cmp=share_to_earn',
    'suntip.nl': 'https://ds1.nl/c/?si=951&li=57956&wi=22848&ws=&co=no',
    'tix.nl': 'https://lt45.net/c/?si=11172&li=1495780&wi=22848&ws=&co=no',
    'belvilla.nl': 'https://tc.tradetracker.net/?c=32870&m=12&a=466779&r=&u=',
    'cruisereizen.nl': 'https://lt45.net/c/?si=10764&li=1477952&wi=22848&ws=&co=no',
    'zoover.nl': 'https://tc.tradetracker.net/?c=35596&m=12&a=466779&r=&u=%2F',
    'prijsvrij.nl': 'https://ds1.nl/c/?si=2916&li=168050&wi=396378&dl=',
    'corendon.nl': 'https://referral.corendon.nl/c?c=38108&m=12&a=466779&r=&u=',
    'stipreizen.nl': 'https://referral.stipreizen.nl/c?c=38110&m=12&a=466779&r=&u=',
    'gofun.nl': 'https://referral.gofun.nl/c?c=38111&m=12&a=466779&r=&u='
  };
  /* Gewone links naar deze sites gaan bij een echte klik via de affiliate-link. */
  var VIA = {
    'corendon.nl': 'https://referral.corendon.nl/c?c=38108&m=12&a=466779&r=&u=',
    'byjune.nl': 'https://referral.byjune.nl/c?c=38109&m=12&a=466779&r=&u=',
    'stipreizen.nl': 'https://referral.stipreizen.nl/c?c=38110&m=12&a=466779&r=&u=',
    'gofun.nl': 'https://referral.gofun.nl/c?c=38111&m=12&a=466779&r=&u='
  };
  var NETWERK = /(^|\.)(ds1\.nl|lt45\.net|bdt9\.net|daisycon\.io|tradedoubler\.com|tradetracker\.net|awin1\.com|dpbolvw\.net|anrdoezrs\.net|jdoqocy\.com|tkqlhce\.com|kqzyfj\.com)$/i;
  var BOT = /bot\b|bot\/|crawl|spider|slurp|facebookexternalhit|embedly|preview|headless|phantom|lighthouse|pagespeed|prerender|python|curl|wget/i;

  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function kaal(host){ return String(host || '').toLowerCase().replace(/^www\./, ''); }

  function isAffiliate(link){
    try {
      var u = new URL(link);
      return NETWERK.test(u.hostname) || /^referral\./i.test(u.hostname) || u.searchParams.has('tt')
        || (/getyourguide\./i.test(u.hostname) && u.searchParams.has('partner_id'));
    } catch (e) { return false; }
  }

  /* De gewone pagina van de aanbieder achter een affiliate-link ('' als dat niet te achterhalen is). */
  function schoon(link){
    var u;
    try { u = new URL(link); } catch (e) { return ''; }
    if (!isAffiliate(link)) return link;
    var q = u.searchParams, host = u.hostname, netwerk = NETWERK.test(host);
    var thuis = /^referral\./i.test(host) ? 'https://www.' + host.replace(/^referral\./i, '')
      : /tradetracker\.net$/i.test(host) && TRADETRACKER[q.get('c')] ? TRADETRACKER[q.get('c')]
      : (netwerk ? '' : u.origin);
    var namen = ['u', 'r', 'url'];
    for (var i = 0; i < namen.length; i++) {
      var v = q.get(namen[i]) || '';
      if (/^https?:\/\//i.test(v)) return v;
      if (v.charAt(0) === '/' && thuis) return thuis + v;
    }
    var m = /url\((https?(?::|%3A)[^)]+)\)/i.exec(link);           /* tradedoubler: ...url(https%3A%2F%2F...) */
    if (m) { try { return decodeURIComponent(m[1]); } catch (e) { return m[1]; } }
    if (CJ[u.pathname] && /(dpbolvw|anrdoezrs|jdoqocy|tkqlhce|kqzyfj)\.(net|com)$/i.test(host)) return CJ[u.pathname];
    if (/getyourguide\./i.test(host)) return u.origin + '/';
    if (DAISYCON[q.get('si')]) return DAISYCON[q.get('si')] + (q.get('dl') || '').replace(/^\/+/, '');
    return thuis ? thuis + '/' : '';
  }

  /* ' href="..." data-vvj-uit="..."' voor een deal-link (voor scripts die HTML bouwen). */
  function attr(link){
    if (!/^https:\/\//i.test(link || '')) return ' href="#"';
    var s = isAffiliate(link) ? schoon(link) : '';
    if (!s) return ' href="' + esc(link) + '"';
    return ' href="' + esc(s) + '" data-vvj-uit="' + esc(link) + '"';
  }

  /* Zet losse affiliate-links in de pagina om (href = gewone link, affiliate-link naar data-vvj-uit). */
  function zetOm(a){
    if (a.hasAttribute('data-vvj-uit')) return;
    var h = a.getAttribute('href');
    if (!h || !isAffiliate(h)) return;
    var s = schoon(h);
    if (!s) return;
    a.setAttribute('data-vvj-uit', h);
    a.setAttribute('href', s);
    var rel = (a.getAttribute('rel') || '').split(/\s+/).filter(Boolean);
    ['sponsored', 'nofollow', 'noopener'].forEach(function(r){ if (rel.indexOf(r) < 0) rel.push(r); });
    a.setAttribute('rel', rel.join(' '));
  }
  function verwerk(root){
    if (!root || root.nodeType !== 1) return;
    if (root.tagName === 'A') zetOm(root);
    Array.prototype.forEach.call(root.querySelectorAll('a[href]'), zetOm);
  }

  function echteBezoeker(e){
    if (e.isTrusted === false) return false;
    if (navigator.webdriver) return false;
    return !BOT.test(navigator.userAgent || '');
  }
  function viaLink(href){
    try {
      var u = new URL(href, location.href), host = kaal(u.hostname), t = VIA[host];
      if (!/^https?:$/.test(u.protocol)) return '';
      if (THUIS[host] && (u.pathname === '/' || u.pathname === '') && !u.search) return THUIS[host];
      if (t) return t + encodeURIComponent(u.href);
      return '';
    } catch (e) { return ''; }
  }
  function klik(e){
    if (e.type === 'auxclick' && e.button !== 1) return;          /* alleen middelklik, geen rechtsklik */
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || !echteBezoeker(e)) return;
    var uit = a.getAttribute('data-vvj-uit') || viaLink(a.getAttribute('href'));
    if (!uit) return;
    var gewoon = a.getAttribute('href');
    a.setAttribute('href', uit);
    clearTimeout(a._vvjTerug);
    a._vvjTerug = setTimeout(function(){ if (a.getAttribute('href') === uit) a.setAttribute('href', gewoon); }, 1000);
  }
  window.addEventListener('click', klik, true);
  window.addEventListener('auxclick', klik, true);

  /* Meteen beginnen met kijken, ook als dit script in de <head> staat: links worden dan al omgezet terwijl de
     pagina wordt opgebouwd, nog voordat iets ze kan inladen. */
  if (window.MutationObserver) {
    new MutationObserver(function(lijst){
      lijst.forEach(function(m){ Array.prototype.forEach.call(m.addedNodes, verwerk); });
    }).observe(document.documentElement, {childList: true, subtree: true});
  }
  verwerk(document.documentElement);
  document.addEventListener('DOMContentLoaded', function(){ verwerk(document.documentElement); });

  window.vvjUit = {schoon: schoon, attr: attr, isAffiliate: isAffiliate, verwerk: verwerk};
  (window.vvjUitWacht || []).forEach(function(f){ try { f(); } catch (e) {} });
  window.vvjUitWacht = null;
})();
