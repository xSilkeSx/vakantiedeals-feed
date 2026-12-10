/* Populaire bestemmingen: rij van 5 fotokaarten die doorlinken naar de bestemmingspagina's.
   Gemaakt voor vakantiedealsvoorjou.nl. Plak in een JouwWeb "Embed code"-element:
     <div class="vvj-populair"></div>
     <script src="https://xsilkesx.github.io/vakantiedeals-feed/bestemmingen-blok.js"></script>
   Opties op de div:
     data-titel="..."                       eigen kop (standaard "Deze bestemmingen zijn nu populair")
     data-bestemmingen="egypte,spanje,..."  vaste keuze (namen uit de lijst BESTEMMINGEN hieronder)
   Zonder data-bestemmingen kiest het blok vanzelf 5 bestemmingen die passen bij het seizoen. */
(function(){
  var BASIS = 'https://xsilkesx.github.io/vakantiedeals-feed/img/bestemmingen/';
  var SITE = 'https://www.vakantiedealsvoorjou.nl/bestemmingen/';

  var BESTEMMINGEN = {
    'egypte':      { naam: 'Egypte',      pad: 'afrika/egypte' },
    'spanje':      { naam: 'Spanje',      pad: 'europa/spanje' },
    'curacao':     { naam: 'Cura\u00e7ao',     pad: 'caribbean/curacao' },
    'thailand':    { naam: 'Thailand',    pad: 'azie/thailand' },
    'dubai':       { naam: 'Dubai',       pad: 'midden-oosten/verenigde-arabische-emiraten', foto: 'verenigde-arabische-emiraten' },
    'griekenland': { naam: 'Griekenland', pad: 'europa/griekenland' },
    'turkije':     { naam: 'Turkije',     pad: 'europa/turkije' },
    'italie':      { naam: 'Itali\u00eb',      pad: 'europa/italie' }
  };

  /* Welke 5 er per seizoen getoond worden (maand 1 t/m 12). */
  var SEIZOEN = {
    winter: ['egypte', 'spanje', 'curacao', 'thailand', 'dubai'],          // dec, jan, feb
    lente:  ['spanje', 'turkije', 'griekenland', 'egypte', 'italie'],       // mrt, apr, mei
    zomer:  ['griekenland', 'turkije', 'spanje', 'italie', 'curacao'],      // jun, jul, aug
    herfst: ['turkije', 'egypte', 'spanje', 'griekenland', 'dubai']         // sep, okt, nov
  };
  function seizoenNu(){
    var m = new Date().getMonth() + 1;
    if (m === 12 || m <= 2) return 'winter';
    if (m <= 5) return 'lente';
    if (m <= 8) return 'zomer';
    return 'herfst';
  }

  if (!document.getElementById('vvj-populair-css')) {
    var lt = document.createElement('link'); lt.rel = 'stylesheet';
    lt.href = 'https://fonts.googleapis.com/css2?family=Oxygen:wght@400;700&display=swap'; document.head.appendChild(lt);
    var st = document.createElement('style'); st.id = 'vvj-populair-css';
    st.textContent = [
      '.vvj-pb{font-family:Oxygen,Nunito,system-ui,sans-serif;max-width:1240px;margin:0 auto;padding:8px 0;color:#0b2236}',
      '.vvj-pb,.vvj-pb *{box-sizing:border-box!important}',
      '.vvj-pb .vvj-pb__titel{font-family:inherit!important;font-size:28px!important;line-height:1.15!important;font-weight:700!important;color:#4caac9!important;margin:0 0 16px!important;padding:0!important;text-transform:none!important;letter-spacing:0!important}',
      '.vvj-pb .vvj-pb__lijst{display:grid!important;grid-template-columns:repeat(5,minmax(0,1fr));gap:20px;list-style:none!important;margin:0!important;padding:4px 0 12px!important}',
      '.vvj-pb .vvj-pb__kaart{margin:0!important;padding:0!important;list-style:none!important;min-width:0}',
      '.vvj-pb .vvj-pb__kaart::before,.vvj-pb .vvj-pb__kaart::marker{content:none!important;display:none!important}',
      '.vvj-pb .vvj-pb__link{position:relative;display:block!important;aspect-ratio:3/4;border-radius:16px;overflow:hidden;background:linear-gradient(150deg,#3aa0d8,#0b3a5b);box-shadow:0 4px 14px rgba(11,58,91,.10);text-decoration:none!important;border:0!important;color:#fff!important;transition:transform .2s,box-shadow .2s}',
      '.vvj-pb .vvj-pb__link:hover,.vvj-pb .vvj-pb__link:focus-visible{transform:translateY(-4px);box-shadow:0 12px 26px rgba(11,58,91,.18)}',
      '.vvj-pb .vvj-pb__link:focus-visible{outline:3px solid #0b3a5b!important;outline-offset:2px}',
      '.vvj-pb .vvj-pb__foto{position:absolute!important;inset:0;width:100%!important;height:100%!important;max-width:none!important;margin:0!important;padding:0!important;object-fit:cover;border:0!important;border-radius:0!important;transition:transform .4s}',
      '.vvj-pb .vvj-pb__link:hover .vvj-pb__foto{transform:scale(1.05)}',
      '.vvj-pb .vvj-pb__tekst{position:absolute;left:0;right:0;bottom:0;padding:48px 16px 16px;background:linear-gradient(to top,rgba(5,25,40,.78),rgba(5,25,40,0))}',
      '.vvj-pb .vvj-pb__naam{display:block;font-size:22px!important;line-height:1.2!important;font-weight:700!important;color:#fff!important;margin:0!important;text-shadow:0 1px 4px rgba(0,0,0,.35)}',
      '.vvj-pb .vvj-pb__meer{display:inline-flex;align-items:center;gap:4px;margin-top:6px;font-size:14px!important;font-weight:700!important;color:#fff!important;opacity:.92}',
      '.vvj-pb .vvj-pb__meer svg{width:14px;height:14px;transition:transform .2s}',
      '.vvj-pb .vvj-pb__link:hover .vvj-pb__meer svg{transform:translateX(3px)}',
      '@media (max-width:900px){.vvj-pb .vvj-pb__lijst{display:flex!important;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;gap:14px}.vvj-pb .vvj-pb__lijst::-webkit-scrollbar{display:none}.vvj-pb .vvj-pb__kaart{flex:0 0 calc((100% - 28px) / 2.6);scroll-snap-align:start}}',
      '@media (max-width:640px){.vvj-pb .vvj-pb__titel{font-size:22px!important}.vvj-pb .vvj-pb__kaart{flex-basis:calc((100% - 14px) / 1.8)}.vvj-pb .vvj-pb__naam{font-size:19px!important}}'
    ].join('');
    document.head.appendChild(st);
  }

  var PIJL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }

  function bouw(el){
    if (el.getAttribute('data-vvj-klaar')) return;
    el.setAttribute('data-vvj-klaar', '1');
    var titel = el.getAttribute('data-titel') || 'Deze bestemmingen zijn nu populair';
    var keuze = (el.getAttribute('data-bestemmingen') || '').toLowerCase().split(',')
      .map(function(s){ return s.trim(); }).filter(function(s){ return BESTEMMINGEN[s]; });
    if (!keuze.length) keuze = SEIZOEN[seizoenNu()];
    var html = '<div class="vvj-pb"><h2 class="vvj-pb__titel">' + esc(titel) + '</h2><ul class="vvj-pb__lijst">';
    keuze.slice(0, 5).forEach(function(k){
      var b = BESTEMMINGEN[k];
      html += '<li class="vvj-pb__kaart"><a class="vvj-pb__link" href="' + SITE + b.pad + '">' +
        '<img class="vvj-pb__foto" src="' + BASIS + (b.foto || k) + '.jpg" alt="' + esc(b.naam) + '" loading="lazy" width="700" height="933">' +
        '<span class="vvj-pb__tekst"><span class="vvj-pb__naam">' + esc(b.naam) + '</span>' +
        '<span class="vvj-pb__meer">Bekijk deals ' + PIJL + '</span></span></a></li>';
    });
    el.innerHTML = html + '</ul></div>';
  }

  function start(){ Array.prototype.forEach.call(document.querySelectorAll('.vvj-populair'), bouw); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
