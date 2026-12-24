/* Linkjes-blok voor de link-in-bio-pagina's (/tiktok en /instagram) van vakantiedealsvoorjou.nl.
   Gebruik in een JouwWeb Embed-blok:
     <div class="vvj-linkjes" data-pagina="tiktok"></div>
     <script src="https://xsilkesx.github.io/vakantiedeals-feed/linkjes-blok.js"></script>
   Met data-stijl="lijst" komen de links als lijst met namen in kolommen (voor /reisorganisaties).
   De knoppen staan in docs/linkjes/<pagina>.json. Affiliate-links staan daar versleuteld in "uit" (zie
   scripts/links_verbergen.py); de knop linkt naar de gewone pagina en uitlink.js gebruikt de affiliate-link alleen
   bij een echte klik. Zo kunnen crawlers geen affiliate-links meer van deze pagina's halen (24-12-2026). */
(function(){
  var BASIS = 'https://xsilkesx.github.io/vakantiedeals-feed/';
  var CSS = '.vvj-linkjes{max-width:640px;margin:0 auto;font-family:inherit}' +
    '.vvj-linkjes__knop{display:block!important;margin:0 0 12px!important;padding:14px 20px!important;border-radius:999px!important;' +
    'background:#4caac9!important;color:#fff!important;text-align:center;font-weight:700;font-size:17px;line-height:1.3;' +
    'text-decoration:none!important;box-shadow:0 3px 10px rgba(11,58,91,.12);transition:transform .15s,background .15s}' +
    '.vvj-linkjes__knop:hover,.vvj-linkjes__knop:focus-visible{background:#2b7f9c!important;transform:translateY(-2px)}' +
    '.vvj-linkjes__tekst{margin:22px 0 12px!important;text-align:center;font-weight:700;font-size:19px}' +
    '.vvj-linkjes__lijn{border:0;border-top:1px solid #dfe8ee;margin:22px 0!important}' +
    '.vvj-linkjes--lijst{max-width:none;columns:3 200px;column-gap:28px}' +
    '.vvj-linkjes--lijst a{display:block;padding:5px 0;color:#2b7f9c!important;font-weight:700;text-decoration:none!important;break-inside:avoid}' +
    '.vvj-linkjes--lijst a:hover{text-decoration:underline!important}';
  if (!document.getElementById('vvj-linkjes-css')) {
    var st = document.createElement('style'); st.id = 'vvj-linkjes-css'; st.textContent = CSS; document.head.appendChild(st);
  }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function metUit(f){
    var klaar = false, een = function(){ if (!klaar) { klaar = true; f(); } };
    if (window.vvjUit) return een();
    (window.vvjUitWacht = window.vvjUitWacht || []).push(een);
    if (!document.getElementById('vvj-uitlink')) {
      var s = document.createElement('script'); s.id = 'vvj-uitlink'; s.async = true;
      s.src = BASIS + 'uitlink.js?v=1'; s.onerror = een; document.head.appendChild(s);
    }
    setTimeout(een, 4000);
  }
  function knop(i, lijst){
    var eigen = /^\//.test(i.link || '');
    var attr = eigen ? ' href="' + esc(i.link) + '"'
      : (window.vvjUit ? window.vvjUit.attr(i) : ' href="' + esc(i.link || '#') + '"') + ' target="_blank" rel="sponsored nofollow noopener"';
    return '<a' + (lijst ? '' : ' class="vvj-linkjes__knop"') + attr + '>' + esc(i.tekst) + '</a>';
  }
  function bouw(plek, j){
    var lijst = plek.getAttribute('data-stijl') === 'lijst';
    if (lijst) plek.classList.add('vvj-linkjes--lijst');
    plek.innerHTML = (j.items || []).map(function(i){
      if (i.soort === 'knop') return knop(i, lijst);
      if (i.soort === 'tekst') return '<p class="vvj-linkjes__tekst">' + esc(i.tekst) + '</p>';
      return '<hr class="vvj-linkjes__lijn">';
    }).join('');
  }
  function vul(){
    var plekken = document.querySelectorAll('.vvj-linkjes:not([data-klaar])');
    Array.prototype.forEach.call(plekken, function(plek){
      plek.setAttribute('data-klaar', '1');
      var naam = (plek.getAttribute('data-pagina') || '').replace(/[^a-z0-9-]/g, '');
      if (!naam) return;
      fetch(BASIS + 'linkjes/' + naam + '.json', {cache: 'no-cache'}).then(function(r){ return r.json(); })
        .then(function(j){ metUit(function(){ bouw(plek, j); }); })
        .catch(function(){ plek.textContent = 'De links konden even niet geladen worden.'; });
    });
    return plekken.length;
  }
  if (!vul()) document.addEventListener('DOMContentLoaded', vul);
})();
