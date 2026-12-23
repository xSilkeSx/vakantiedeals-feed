/* Deals van vandaag: laadt de dealkaarten in elk <div class="vvj-deals-plek">. Gemaakt voor vakantiedealsvoorjou.nl */
(function(){
  if (!document.getElementById('vvj-deals-css')) {
    var lt = document.createElement('link'); lt.rel = 'stylesheet';
    lt.href = 'https://fonts.googleapis.com/css2?family=Oxygen:wght@400;700&display=swap'; document.head.appendChild(lt);
    var st = document.createElement('style'); st.id = 'vvj-deals-css'; st.textContent = ".vvj-deals{font-family:Oxygen,Nunito,system-ui,sans-serif;max-width:1240px;margin:0 auto;padding:8px 0;color:#0b2236}.vvj-deals,.vvj-deals *{box-sizing:border-box!important}.vvj-deals .vvj-deals__kop{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 24px;margin:0 0 16px!important}.vvj-deals .vvj-deals__rechts{display:flex;align-items:center;gap:16px;margin-left:auto}.vvj-deals .vvj-deals__pijlen{display:flex;gap:8px}.vvj-deals .vvj-pijl{display:flex!important;align-items:center;justify-content:center;width:44px!important;height:44px!important;min-width:0!important;margin:0!important;padding:0!important;border:2px solid #4caac9!important;border-radius:50%!important;background:#fff!important;color:#4caac9!important;font:700 22px/1 Oxygen,system-ui,sans-serif!important;cursor:pointer;box-shadow:none!important;transition:background .15s,color .15s}.vvj-deals .vvj-pijl:hover:not(:disabled){background:#4caac9!important;color:#fff!important}.vvj-deals .vvj-pijl:disabled{opacity:.35;cursor:default}.vvj-deals .vvj-pijl:focus-visible{outline:3px solid #0b3a5b!important;outline-offset:2px}.vvj-deals .vvj-pijl svg{width:20px;height:20px;display:block}.vvj-deals .vvj-deals__titel{font-family:inherit!important;font-size:28px!important;line-height:1.15!important;font-weight:700!important;color:#4caac9!important;margin:0!important;padding:0!important;text-transform:none!important;letter-spacing:0!important}.vvj-deals .vvj-deals__alles{font-size:16px!important;font-weight:800!important;color:#4caac9!important;text-decoration:none!important;border:0!important;box-shadow:none!important}.vvj-deals .vvj-deals__alles:hover{text-decoration:underline!important}.vvj-deals .vvj-deals__lijst{--n:3.5;--gap:18px;display:flex!important;gap:var(--gap);overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x mandatory;scroll-behavior:smooth;scrollbar-width:none;list-style:none!important;margin:0!important;padding:4px 0 12px!important}.vvj-deals .vvj-deals__lijst::-webkit-scrollbar{display:none}.vvj-deals .vvj-kaart{flex:0 0 calc((100% - (var(--n) - .5) * var(--gap)) / var(--n));scroll-snap-align:start;display:flex;flex-direction:column;margin:0!important;padding:0!important;list-style:none!important;background:#fff;border:1px solid #dbe6ee;border-radius:16px;overflow:hidden;box-shadow:0 4px 14px rgba(11,58,91,.06);transition:transform .2s,box-shadow .2s;min-width:0}.vvj-deals .vvj-kaart::before,.vvj-deals .vvj-kaart::marker{content:none!important;display:none!important}.vvj-deals .vvj-kaart:hover{transform:translateY(-4px);box-shadow:0 12px 26px rgba(11,58,91,.14)}.vvj-deals .vvj-kaart__beeld{position:relative;height:170px;flex:none;background:radial-gradient(circle at 80% 28%,rgba(255,231,150,.6) 0 26px,rgba(255,231,150,.2) 27px 48px,transparent 49px),linear-gradient(150deg,var(--a,#3aa0d8),var(--b,#0b3a5b))}.vvj-deals .vvj-kaart__foto{position:absolute!important;inset:0;width:100%!important;height:100%!important;max-width:none!important;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;object-fit:cover}.vvj-deals .vvj-label{position:absolute;top:12px;left:12px;z-index:1;font-size:13px;font-weight:700;line-height:1;padding:7px 11px;border-radius:999px;background:#4caac9;color:#0b2236}.vvj-deals .vvj-label--last{background:#d9483b;color:#fff}.vvj-deals .vvj-label--ai{background:#0b3a5b;color:#fff}.vvj-deals .vvj-label--eigen{color:#fff}.vvj-deals .vvj-cijfer{position:absolute;right:12px;bottom:12px;z-index:1;display:flex;align-items:center;gap:6px;background:#fff;border-radius:10px;padding:5px 8px;font-size:13px;font-weight:700;color:#4d6577;line-height:1}.vvj-deals .vvj-cijfer b{background:#0b3a5b;color:#fff;border-radius:6px;padding:4px 6px;font-weight:700}.vvj-deals .vvj-kaart__body{display:flex;flex-direction:column;gap:10px;flex:1;padding:16px!important;margin:0!important}.vvj-deals .vvj-kaart__titel{font-family:inherit!important;font-size:18px!important;line-height:1.25!important;font-weight:700!important;color:#111!important;margin:0!important;padding:0!important;text-transform:none!important;letter-spacing:0!important}.vvj-deals .vvj-kaart__meta{display:grid;gap:5px;list-style:none!important;margin:0!important;padding:0!important}.vvj-deals .vvj-kaart__meta li{position:relative;margin:0!important;padding:0 0 0 24px!important;list-style:none!important;font-size:14px!important;line-height:1.35!important;color:#33495a!important}.vvj-deals .vvj-kaart__meta li::marker{content:none!important}.vvj-deals .vvj-kaart__meta li::before{content:\"\"!important;display:block!important;position:absolute;left:0;top:1px;width:17px;height:17px;background:center/17px no-repeat}.vvj-deals .vvj-m-plaats::before{background-image:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%234caac9' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z'/%3E%3Ccircle cx='12' cy='9.5' r='2.5'/%3E%3C/svg%3E\")!important}.vvj-deals .vvj-m-datum::before{background-image:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%234caac9' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3.5' y='5' width='17' height='15' rx='2'/%3E%3Cpath d='M3.5 10h17M8 3v4M16 3v4'/%3E%3C/svg%3E\")!important}.vvj-deals .vvj-m-eten::before{background-image:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%234caac9' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 21V3c-2.5 1.5-3.5 4-3.5 8h3.5'/%3E%3C/svg%3E\")!important}.vvj-deals .vvj-m-vlucht::before{background-image:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%234caac9' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15.5l-8-5V5a1.5 1.5 0 0 0-3 0v5.5l-8 5v2l8-2.5V20l-2.5 1.5V23L12 22l4.5 1v-1.5L14 20v-5l7 2.5z'/%3E%3C/svg%3E\")!important}.vvj-deals .vvj-kaart__voet{display:flex;align-items:flex-end;justify-content:space-between;gap:10px;margin-top:auto!important;padding-top:10px!important;border-top:1px dashed #dbe6ee}.vvj-deals .vvj-prijs{display:flex;flex-direction:column;line-height:1.1}.vvj-deals .vvj-prijs small{font-size:13px;font-weight:700;color:#4d6577}.vvj-deals .vvj-prijs b{font-size:26px;font-weight:700;color:#111;white-space:nowrap}.vvj-deals .vvj-prijs b span{font-size:13px;font-weight:700;color:#4d6577}.vvj-deals .vvj-kaart__knop{display:inline-flex!important;align-items:center;justify-content:center;flex:none;min-height:44px;padding:0 16px!important;margin:0!important;border:0!important;border-radius:10px!important;background:#4caac9!important;color:#fff!important;font-size:15px!important;font-weight:700!important;text-decoration:none!important;box-shadow:0 3px 0 #3a8fab!important;white-space:nowrap}.vvj-deals .vvj-kaart__knop:focus-visible,.vvj-deals .vvj-deals__alles:focus-visible{outline:3px solid #0b3a5b!important;outline-offset:3px}.vvj-deals .vvj-kaart__bron{font-size:12px!important;line-height:1.3!important;color:#6b8191!important;margin:0!important;padding:0!important}.vvj-deals .vvj-sterren{position:absolute;right:12px;bottom:12px;z-index:1;background:#fff;border-radius:10px;padding:5px 8px;font-size:13px;line-height:1;color:#e98a00;letter-spacing:1px}.vvj-deals .vvj-prijs s{font-size:14px;font-weight:700;color:#7d93a3}.vvj-deals .vvj-deals__stand{font-size:13px!important;color:#6b8191!important;margin:12px 0 0!important;padding:0!important}.vvj-deals .vvj-kaart--laden .vvj-kaart__beeld{background:#e6eef4}.vvj-deals .vvj-kaart--laden .vvj-kaart__body{min-height:200px;background:linear-gradient(90deg,#f1f6f9 25%,#e6eef4 50%,#f1f6f9 75%) 0 0/200% 100%;animation:vvj-glans 1.4s linear infinite}@keyframes vvj-glans{to{background-position:-200% 0}}.vvj-deals .vvj-deals__leeg{grid-column:1/-1;font-size:16px;color:#4d6577;margin:0;padding:24px;background:#f4f8fb;border-radius:16px;text-align:center;list-style:none}@media(prefers-reduced-motion:reduce){.vvj-deals .vvj-kaart--laden .vvj-kaart__body{animation:none}}.vvj-deals .vvj-reserve{display:none!important}.vvj-deals .vvj-deals__onder{display:flex;justify-content:center;align-items:center;gap:0;margin:4px 0 0!important;padding:0!important}.vvj-deals .vvj-deals__onder[hidden]{display:none!important}.vvj-deals .vvj-stip{display:flex!important;align-items:center;justify-content:center;width:auto!important;min-width:0!important;height:28px!important;margin:0!important;padding:0 4px!important;border:0!important;background:none!important;box-shadow:none!important;cursor:pointer}.vvj-deals .vvj-stip::before{content:\"\";display:block;width:8px;height:8px;border-radius:99px;background:#d5dde3;transition:width .25s,background .25s}.vvj-deals .vvj-stip:hover::before{background:#a9bcc7}.vvj-deals .vvj-stip[aria-current=\"true\"]::before{width:26px;background:#4caac9}.vvj-deals .vvj-stip:focus-visible{outline:2px solid #0b3a5b!important;outline-offset:1px;border-radius:99px}@media(prefers-reduced-motion:reduce){.vvj-deals .vvj-stip::before{transition:none}}.vvj-deals .vvj-kaart__bron{display:flex!important;align-items:center;gap:6px;flex-wrap:wrap}.vvj-deals .vvj-logo{display:inline-block!important;height:22px;width:auto!important;max-width:100px!important;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;box-shadow:none!important;object-fit:contain;vertical-align:middle}.vvj-deals br,.vvj-deals p:empty{display:none!important}@media(max-width:1000px){.vvj-deals .vvj-deals__lijst{--n:2.5}}@media(max-width:640px){.vvj-deals .vvj-deals__lijst{--n:1.5;--gap:12px}.vvj-deals .vvj-kaart:hover{transform:none}.vvj-deals .vvj-deals__titel{font-size:22px!important}.vvj-deals .vvj-kaart__beeld{height:110px}.vvj-deals .vvj-label{top:8px;left:8px;font-size:11px;padding:5px 8px}.vvj-deals .vvj-sterren{right:8px;bottom:8px;font-size:11px;padding:4px 6px}.vvj-deals .vvj-kaart__body{gap:8px;padding:10px!important}.vvj-deals .vvj-kaart__titel{font-size:15px!important;line-height:1.25!important}.vvj-deals .vvj-kaart__meta li{font-size:12px!important;padding-left:19px!important}.vvj-deals .vvj-kaart__meta li::before{width:14px;height:14px;background-size:14px}.vvj-deals .vvj-m-eten{display:none!important}.vvj-deals .vvj-kaart__voet{flex-direction:column;align-items:stretch;gap:8px;padding-top:8px!important}.vvj-deals .vvj-prijs b{font-size:20px}.vvj-deals .vvj-kaart__knop{min-height:40px;font-size:14px!important;padding:0 10px!important}.vvj-deals .vvj-kaart__bron{font-size:11px!important}}@media(prefers-reduced-motion:reduce){.vvj-deals .vvj-kaart{transition:none}.vvj-deals .vvj-kaart:hover{transform:none}}"; document.head.appendChild(st);
  }
  var BINNEN = "<div class=\"vvj-deals__kop\"><h2 class=\"vvj-deals__titel\" id=\"vvj-deals-titel\">Deals van vandaag</h2><div class=\"vvj-deals__rechts\"><a class=\"vvj-deals__alles\" href=\"LINK-ALLE-DEALS\">Bekijk alle deals</a><div class=\"vvj-deals__pijlen\"><button class=\"vvj-pijl\" type=\"button\" data-r=\"-1\" aria-label=\"Vorige deals\"><svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M15 5l-7 7 7 7\"/></svg></button><button class=\"vvj-pijl\" type=\"button\" data-r=\"1\" aria-label=\"Volgende deals\"><svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M9 5l7 7-7 7\"/></svg></button></div></div></div><ul class=\"vvj-deals__lijst\" aria-busy=\"true\"><li class=\"vvj-kaart vvj-kaart--laden\" aria-hidden=\"true\"><div class=\"vvj-kaart__beeld\"></div><div class=\"vvj-kaart__body\"></div></li><li class=\"vvj-kaart vvj-kaart--laden\" aria-hidden=\"true\"><div class=\"vvj-kaart__beeld\"></div><div class=\"vvj-kaart__body\"></div></li><li class=\"vvj-kaart vvj-kaart--laden\" aria-hidden=\"true\"><div class=\"vvj-kaart__beeld\"></div><div class=\"vvj-kaart__body\"></div></li></ul><div class=\"vvj-deals__onder\" hidden></div><p class=\"vvj-deals__stand\"></p>";
  document.querySelectorAll('.vvj-deals-plek:not([data-klaar])').forEach(function(plek, i){
    plek.setAttribute('data-klaar', '1');
    var s = document.createElement('section');
    s.className = 'vvj-deals';
    var eigenBron = plek.getAttribute('data-bron') || '';
    /* data-bron: een ander bestand van deze site (bijv. kerstmarkten.json); andere adressen worden genegeerd */
    s.setAttribute('data-bron', /^https:\/\/xsilkesx\.github\.io\/vakantiedeals-feed\/[\w\/-]+\.json$/.test(eigenBron) ? eigenBron : 'https://xsilkesx.github.io/vakantiedeals-feed/deals.json');
    ['aantal','thema','land','plaats','continent','aanbieder','maand','vanaf','tot','volgorde'].forEach(function(k){ s.setAttribute('data-' + k, plek.getAttribute('data-' + k) || ''); });
    s.innerHTML = BINNEN.replace(/vvj-deals-titel/g, 'vvj-deals-titel-' + i);
    s.setAttribute('aria-labelledby', 'vvj-deals-titel-' + i);
    var titel = plek.getAttribute('data-titel'), alles = plek.getAttribute('data-alles');
    if (titel) s.querySelector('.vvj-deals__titel').textContent = titel;
    var a = s.querySelector('.vvj-deals__alles');
    if (alles && /^https?:\/\//.test(alles)) a.setAttribute('href', alles); else a.remove();
    plek.appendChild(s);
  });

  /* Uitgaande links: alleen echte klikken tellen (uitlink.js, zie daar). De kaarten worden pas gebouwd als uitlink.js
     er is, zodat er nooit een affiliate-link als gewone link in de pagina staat. */
  function metUit(f){
    var klaar = false, een = function(){ if (!klaar) { klaar = true; f(); } };
    if (window.vvjUit) return een();
    (window.vvjUitWacht = window.vvjUitWacht || []).push(een);
    if (!document.getElementById('vvj-uitlink')) {
      var s = document.createElement('script'); s.id = 'vvj-uitlink'; s.async = true;
      s.src = 'https://xsilkesx.github.io/vakantiedeals-feed/uitlink.js?v=1'; s.onerror = een;
      document.head.appendChild(s);
    }
    setTimeout(een, 4000);
  }
  function linkAttr(d){ var link = d && d.link; return window.vvjUit ? window.vvjUit.attr(d) : ' href="' + url(link) + '"'; }
  var MAANDEN = ['jan','feb','mrt','apr','mei','jun','jul','aug','sep','okt','nov','dec'];
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function url(s){ return /^https:\/\//.test(s || '') ? esc(s) : ''; }
  var WERELDDELEN = {
    'europa': ['griekenland','spanje','turkije','nederland','duitsland','portugal','italie','oostenrijk','kroatie','frankrijk','cyprus','bulgarije','belgie','albanie','tsjechie','montenegro','denemarken','polen','zwitserland','georgie','groot-brittannie','verenigd koninkrijk','engeland','schotland','ierland','mk','macedonie','noord-macedonie','lv','letland','ee','estland','litouwen','luxemburg','finland','malta','canarische eilanden','ijsland','zweden','noorwegen','slovenie','hongarije','andorra','slowakije','roemenie','servie','bosnie','monaco'],
    'caribbean': ['curacao','bonaire','aruba','sint maarten','dominicaanse republiek','jamaica','cuba','barbados','bahamas'],
    'afrika': ['egypte','tunesie','marokko','kaapverdie','gambia','tanzania','zanzibar','mauritius','seychellen','kenia','zuid-afrika','senegal','namibie'],
    'azie': ['indonesie','thailand','maleisie','sri lanka','vietnam','japan','cambodja','filipijnen','malediven','india','china','singapore','laos','zuid-korea'],
    'midden-oosten': ['verenigde arabische emiraten','dubai / emiraten','dubai','qatar','oman','jordanie','israel','bahrein','saoedi-arabie'],
    'noord-amerika': ['amerika','vs','verenigde staten','canada','mexico']
  };
  var LAND_DEEL = {};
  Object.keys(WERELDDELEN).forEach(function(w){ WERELDDELEN[w].forEach(function(l){ LAND_DEEL[l] = w; }); });
  function werelddeel(land){ return LAND_DEEL[String(land || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim()] || ''; }
  function euro(n){ n = Number(n); return '€ ' + n.toLocaleString('nl-NL', n % 1 ? {minimumFractionDigits: 2, maximumFractionDigits: 2} : {}); }
  function dag(iso){ if (!iso) return ''; var d = new Date(iso + 'T12:00:00'); return isNaN(d) ? '' : d.getDate() + ' ' + MAANDEN[d.getMonth()]; }
  var KLEUREN = [['#f08a4b','#d9483b'],['#3aa0d8','#0b3a5b'],['#2fb9a6','#4caac9'],['#4caac9','#e76f2c'],['#ff7a59','#c2185b']];
  var zichtbaar = 6;
  var LOGOS = {'vakantiedealsvoorjou':['vakantiedeals-voor-jou',26],'prijsvrij':['prijsvrij',32],'devakantiediscounter':['de-vakantiediscounter',23],'vakantiediscounter':['de-vakantiediscounter',23],'corendon':['corendon',18],'sunweb':['sunweb',18],'elizawashere':['eliza-was-here',30],'dreizen':['d-reizen',20],'bebsy':['bebsy',25],'centerparcs':['center-parcs',13],'landal':['landal',25],'byjune':['by-june',32],'beerzebulten':['beerze-bulten',28],'zoweg':['zoweg',28],'roompot':['roompot',32],'bungalowspecials':['bungalowspecials',16],'333travel':['333travel',32],'reisknaller':['reisknaller',19],'zoover':['zoover',20],'vialuxury':['vialuxury',32]};
  function bron(d){
    var naam = String(d.aanbieder || ''), k = naam.toLowerCase().replace(/[^a-z0-9]/g, ''), logo = LOGOS[k];
    if (!logo) return esc(naam);
    /* elk logo krijgt een eigen hoogte, zodat smalle en brede logo's ongeveer even groot ogen */
    return '<img class="vvj-logo" src="https://xsilkesx.github.io/vakantiedeals-feed/logos/' + logo[0] + '.png" alt="' + esc(naam) + '" style="height:' + logo[1] + 'px!important" onerror="this.replaceWith(this.alt)">';
  }
  /* Vakantieparken geven de prijs voor het hele verblijf (huisje of plek), niet per persoon.
     Een deal met een eigen d.eenheid (kerstmarkten.json) houdt die. */
  var PARKEN = ['centerparcs','landal','roompot','bungalowspecials','beerzebulten'];
  function eenheid(d){
    if (d.eenheid != null) return d.eenheid;
    return PARKEN.indexOf(String(d.aanbieder || '').toLowerCase().replace(/[^a-z0-9]/g, '')) > -1 ? 'per verblijf' : 'p.p.';
  }
  function kaart(d, i){
    var th = d.themas || [], label = '', klasse = 'vvj-label';
    if (d.label) { label = d.label; klasse += ' vvj-label--eigen'; }
    else if (th.indexOf('lastminute') > -1) { label = 'Last minute'; klasse += ' vvj-label--last'; }
    else if (d.korting >= 15) { label = d.korting + '% korting'; }
    else if (th.indexOf('allinclusive') > -1) { label = 'All inclusive'; klasse += ' vvj-label--ai'; }
    else if (i === 0) { label = 'Tip!'; }
    var k = KLEUREN[i % KLEUREN.length];
    var plaats = [d.plaats, d.land].filter(Boolean).join(', ');
    var duur = [d.dagen ? d.dagen + ' dagen' : '', d.vertrek ? 'vertrek ' + dag(d.vertrek) : ''].filter(Boolean).join(' · ');
    var meta = '';
    if (plaats) meta += '<li class="vvj-m-plaats">' + esc(plaats) + '</li>';
    if (duur) meta += '<li class="vvj-m-datum">' + esc(duur) + '</li>';
    if (d.verzorging) meta += '<li class="vvj-m-eten">' + esc(d.verzorging) + '</li>';
    if (d.vlucht && d.luchthaven) meta += '<li class="vvj-m-vlucht">' + esc(d.luchthaven) + '</li>';
    return '<li class="vvj-kaart' + (i >= zichtbaar ? ' vvj-reserve' : '') + '" style="--a:' + k[0] + ';--b:' + k[1] + '">'
      + '<div class="vvj-kaart__beeld"><img class="vvj-kaart__foto" src="' + url(d.foto) + '" alt="">'
      + (label ? '<span class="' + klasse + '">' + esc(label) + '</span>' : '')
      + (d.sterren ? '<span class="vvj-sterren" aria-label="' + d.sterren + ' sterren">' + '★★★★★'.slice(0, d.sterren) + '</span>' : '') + '</div>'
      + '<div class="vvj-kaart__body"><h3 class="vvj-kaart__titel">' + esc(d.titel) + '</h3>'
      + (meta ? '<ul class="vvj-kaart__meta">' + meta + '</ul>' : '')
      + '<div class="vvj-kaart__voet"><span class="vvj-prijs"><small>vanaf' + (d.oud ? ' <s>' + euro(d.oud) + '</s>' : '') + '</small><b>' + euro(d.prijs) + ' <span>' + esc(eenheid(d)) + '</span></b></span>'
      + '<a class="vvj-kaart__knop"' + linkAttr(d) + ' rel="sponsored nofollow noopener" target="_blank">Bekijk deal</a></div>'
      + '<p class="vvj-kaart__bron">Gevonden bij ' + bron(d) + '</p></div></li>';
  }
  /* Elke dag een andere selectie: de eigen deals (eigen-deals.json) staan altijd vooraan in deals.json,
     dus zonder dit toonde het blok elke dag dezelfde kaarten. Nu: per dag een andere volgorde,
     ongeveer 1 op de 3 kaarten een eigen deal, de rest uit de beste ~150 deals van de feeds.
     Minstens de helft van de feed-kaarten komt van Prijsvrij en de VakantieDiscounter (Silke 21-12), om en om.
     Wie de vaste volgorde van deals.json wil: data-volgorde="vast" op de plek-div. */
  var VOORRANG = ['prijsvrij', 'vakantiediscounter'];
  /* om en om: een deal van Prijsvrij of de VakantieDiscounter (die twee ook om en om), dan de eerstvolgende andere deal */
  function voorrang(lijst){
    var groepen = VOORRANG.map(function(){ return []; }), rest = [], uit = [], beurt = 0;
    lijst.forEach(function(d){
      var naam = String(d.aanbieder || '').toLowerCase(), i = -1;
      VOORRANG.forEach(function(v, k){ if (naam.indexOf(v) > -1) i = k; });
      (i > -1 ? groepen[i] : rest).push(d);
    });
    while (rest.length || groepen.some(function(g){ return g.length; })) {
      for (var k = 0; k < groepen.length; k++) {
        var g = groepen[(beurt + k) % groepen.length];
        if (g.length) { uit.push(g.shift()); beurt = (beurt + k + 1) % groepen.length; break; }
      }
      if (rest.length) uit.push(rest.shift());
    }
    return uit;
  }
  function dagVolgorde(lijst, aantal, volgorde){
    if (String(volgorde || '').toLowerCase() === 'vast') return lijst;
    var n = new Date(), zaad = n.getFullYear() * 10000 + (n.getMonth() + 1) * 100 + n.getDate();
    function rnd(){ zaad = (zaad + 0x6D2B79F5) | 0; var t = Math.imul(zaad ^ (zaad >>> 15), 1 | zaad); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
    function schud(a){ a = a.slice(); for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
    var eigen = [], feed = [];
    lijst.forEach(function(d){ (d.aanbieder === 'Vakantiedeals voor jou' ? eigen : feed).push(d); });
    var top = Math.max(150, aantal * 4);
    eigen = schud(eigen); feed = voorrang(schud(feed.slice(0, top))).concat(feed.slice(top));
    var uit = [];
    while (eigen.length || feed.length) {
      if (eigen.length && (uit.length % 3 === 0 || !feed.length)) uit.push(eigen.shift()); else uit.push(feed.shift());
    }
    return uit;
  }
  document.querySelectorAll('.vvj-deals[data-bron]:not([data-geladen])').forEach(function(blok){ blok.setAttribute('data-geladen','1');
    var lijst = blok.querySelector('.vvj-deals__lijst'), stand = blok.querySelector('.vvj-deals__stand');
    var aantal = parseInt(blok.getAttribute('data-aantal'), 10) || 12;
    var thema = (blok.getAttribute('data-thema') || '').toLowerCase().replace(/[\s-]/g, '');
    /* data-land: één land of meerdere met komma's ("Engeland, Groot-Brittannie"); hoofdletters en accenten tellen niet mee */
    function kaal(t){ return String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim(); }
    var landen = (blok.getAttribute('data-land') || '').split(',').map(kaal).filter(Boolean), land = landen.length;
    /* data-plaats: stad, eiland of streek ("Kreta", of meerdere met komma's: "Boedapest, Budapest"). Telt mee als de plaats
       van de deal zo heet, of als een deel van de link zo heet (/griekenland/kreta/malia/...). Een deel van een woord telt
       niet, zodat "Kos" geen deals uit Vassilikos geeft. */
    function slug(t){ return kaal(t).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
    var plaatsen = (blok.getAttribute('data-plaats') || '').split(',').map(slug).filter(Boolean);
    function inPlaats(d){
      if (plaatsen.indexOf(slug(d.plaats)) > -1) return true;
      return String(d.link || '').replace(/^https?:\/\/[^\/]+/, '').split(/[?#]/)[0].split('/').some(function(deel){ return plaatsen.indexOf(slug(deel)) > -1; });
    }
    var aanbieder = (blok.getAttribute('data-aanbieder') || '').toLowerCase();
    /* data-maand: "december" (eerstvolgende december) of "2026-12" -> alleen deals met vertrek in die maand */
    var maand = (blok.getAttribute('data-maand') || '').toLowerCase().trim();
    var NAMEN = ['januari','februari','maart','april','mei','juni','juli','augustus','september','oktober','november','december'];
    if (NAMEN.indexOf(maand) > -1) {
      var nu = new Date(), mi = NAMEN.indexOf(maand), jaar = nu.getFullYear() + (mi < nu.getMonth() ? 1 : 0);
      maand = jaar + '-' + ('0' + (mi + 1)).slice(-2);
    }
    /* data-vanaf / data-tot: "2027-04-24" -> alleen deals met vertrek op of na 'vanaf' en terugkomst (vertrek + dagen, onbekend = 8 dagen) op of voor 'tot' */
    var vanaf = (blok.getAttribute('data-vanaf') || '').trim(), tot = (blok.getAttribute('data-tot') || '').trim();
    function terug(d){ var v = new Date(String(d.vertrek || '') + 'T12:00:00'); if (isNaN(v)) return ''; v.setDate(v.getDate() + Math.max(0, (parseInt(d.dagen, 10) || 8) - 1)); return v.getFullYear() + '-' + ('0' + (v.getMonth() + 1)).slice(-2) + '-' + ('0' + v.getDate()).slice(-2); }
    /* data-continent: europa, caribbean, afrika, azie, midden-oosten, noord-amerika -> alleen deals uit landen in dat werelddeel */
    var continent = (blok.getAttribute('data-continent') || '').toLowerCase().trim();
    var bron = blok.getAttribute('data-bron');
    window.vvjData = window.vvjData || {};
    if (!window.vvjData[bron]) window.vvjData[bron] = fetch(bron, {cache: 'no-cache'}).then(function(r){ if (!r.ok) throw r.status; return r.json(); });
    window.vvjData[bron].then(function(data){ return new Promise(function(ok){ metUit(function(){ ok(data); }); }); }).then(function(data){
      var deals = (data.deals || []).filter(function(d){
        return url(d.link) && url(d.foto) && (!thema || (d.themas || []).indexOf(thema) > -1)
          && (!land || landen.indexOf(kaal(d.land)) > -1)
          && (!plaatsen.length || inPlaats(d))
          && (!continent || werelddeel(d.land) === continent)
          && (!aanbieder || (d.aanbieder || '').toLowerCase().indexOf(aanbieder) > -1)
          && (!maand || String(d.vertrek || '').slice(0, 7) === maand)
          && (!vanaf || String(d.vertrek || '') >= vanaf)
          && (!tot || (terug(d) && terug(d) <= tot));
      });
      deals = dagVolgorde(deals, aantal, blok.getAttribute('data-volgorde')).slice(0, aantal + 30);
      lijst.removeAttribute('aria-busy');
      if (!deals.length) { lijst.innerHTML = '<li class="vvj-deals__leeg">Er zijn op dit moment geen deals in deze categorie. Kijk morgen nog eens!</li>'; return; }
      var gezien = {}, opPagina = window.vvjGetoond = window.vvjGetoond || {};
      function sleutel(d){ return String(d.titel || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\b(hotel|resort|by|affiliated|the|appartementen|apartments)\b/g, '').replace(/[^a-z0-9]/g, ''); }
      /* geen dubbele deals: niet binnen dit blok en niet als een ander blok op de pagina hem al toont */
      deals = deals.filter(function(d){ var k = sleutel(d); if (gezien[k] || opPagina[k]) return false; gezien[k] = 1; return true; });
      if (!deals.length) { lijst.innerHTML = '<li class="vvj-deals__leeg">Er zijn op dit moment geen andere deals in deze categorie. Kijk morgen nog eens!</li>'; return; }
      deals.slice(0, aantal).forEach(function(d){ opPagina[sleutel(d)] = 1; });
      zichtbaar = aantal;
      lijst.innerHTML = deals.map(kaart).join('');
      /* Een deal zonder werkende foto halen we weg; een reservekaart neemt zijn plek in. */
      function weg(img){
        var li = img.closest('.vvj-kaart'); if (!li || !li.parentNode) return;
        var wasZichtbaar = !li.classList.contains('vvj-reserve');
        li.parentNode.removeChild(li);
        if (wasZichtbaar) { var r = lijst.querySelector('.vvj-reserve'); if (r) r.classList.remove('vvj-reserve'); }
        if (typeof stand2 === 'function') stand2();
      }
      /* pijltjes: per klik schuift de rij één kaart op */
      var pijlen = blok.querySelectorAll('.vvj-pijl');
      var onder = blok.querySelector('.vvj-deals__onder'), stippen = [];
      function stap(){ var k = lijst.querySelector('.vvj-kaart:not(.vvj-reserve)'); return k ? k.getBoundingClientRect().width + parseFloat(getComputedStyle(lijst).columnGap || 0) : 1; }
      function posities(){
        var totaal = lijst.querySelectorAll('.vvj-kaart:not(.vvj-reserve)').length;
        return Math.max(1, totaal - Math.max(1, Math.floor((lijst.clientWidth + 2) / stap())) + 1);
      }
      /* bolletjes: één per stap; het actieve bolletje is een langer streepje */
      function maakStippen(){
        var n = posities();
        if (n === stippen.length) return;
        onder.innerHTML = '';
        stippen = [];
        for (var i = 0; i < n; i++) {
          var b = document.createElement('button');
          b.type = 'button'; b.className = 'vvj-stip'; b.setAttribute('aria-label', 'Ga naar deal ' + (i + 1));
          (function(i){ b.addEventListener('click', function(){
            lijst.scrollTo({left: i === n - 1 ? lijst.scrollWidth : i * stap(), behavior: 'smooth'});
          }); })(i);
          onder.appendChild(b); stippen.push(b);
        }
      }
      function stand2(){
        var max = lijst.scrollWidth - lijst.clientWidth;
        var begin = lijst.scrollLeft <= 2, eind = lijst.scrollLeft >= max - 2;
        pijlen.forEach(function(b){ b.disabled = b.getAttribute('data-r') === '-1' ? begin : eind; });
        onder.hidden = max <= 2;
        maakStippen();
        var actief = eind ? stippen.length - 1 : Math.min(stippen.length - 1, Math.round(lijst.scrollLeft / stap()));
        stippen.forEach(function(b, i){ b.setAttribute('aria-current', i === actief ? 'true' : 'false'); });
      }
      pijlen.forEach(function(b){ b.addEventListener('click', function(){
        var k = lijst.querySelector('.vvj-kaart:not(.vvj-reserve)'); if (!k) return;
        var stap = k.getBoundingClientRect().width + parseFloat(getComputedStyle(lijst).columnGap || 0);
        lijst.scrollBy({left: stap * parseInt(b.getAttribute('data-r'), 10), behavior: 'smooth'});
      }); });
      lijst.addEventListener('scroll', function(){ window.requestAnimationFrame(stand2); }, {passive: true});
      lijst.setAttribute('tabindex', '0');
      lijst.addEventListener('keydown', function(e){ if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); pijlen[e.key === 'ArrowRight' ? 1 : 0].click(); } });
      window.addEventListener('resize', stand2);
      setTimeout(stand2, 50); setTimeout(stand2, 1500);
      lijst.querySelectorAll('.vvj-kaart__foto').forEach(function(img){
        if (img.complete && !img.naturalWidth) { weg(img); return; }
        img.addEventListener('error', function(){ weg(img); });
        img.addEventListener('load', function(){ if (img.naturalWidth < 50) weg(img); });
      });
      var b = new Date(data.bijgewerkt);
      if (!isNaN(b)) stand.textContent = 'Prijzen bijgewerkt op ' + b.toLocaleDateString('nl-NL', {day: 'numeric', month: 'long'}) + '. Op = op, de actuele prijs zie je bij de aanbieder.';
    }).catch(function(){
      lijst.removeAttribute('aria-busy');
      lijst.innerHTML = '<li class="vvj-deals__leeg">De deals konden even niet geladen worden. Bekijk ze via de knop hierboven.</li>';
    });
  });

})();
