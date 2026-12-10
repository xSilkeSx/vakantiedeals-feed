/* TikTok-filmpjes: toont een rij videokaarten in elk <div class="vvj-tiktok">. Gemaakt voor vakantiedealsvoorjou.nl
   Opties op de div: data-titel="..." (kop), data-aantal="12" (max. aantal filmpjes). */
(function(){
  var BASIS = 'https://xsilkesx.github.io/vakantiedeals-feed/';
  var PROFIEL = 'https://www.tiktok.com/@vakantiedeals.voorjou';

  if (!document.getElementById('vvj-tiktok-css')) {
    var lt = document.createElement('link'); lt.rel = 'stylesheet';
    lt.href = 'https://fonts.googleapis.com/css2?family=Oxygen:wght@400;700&display=swap'; document.head.appendChild(lt);
    var st = document.createElement('style'); st.id = 'vvj-tiktok-css';
    st.textContent = [
      '.vvj-tt{font-family:Oxygen,Nunito,system-ui,sans-serif;max-width:1240px;margin:0 auto;padding:8px 0;color:#0b2236}',
      '.vvj-tt,.vvj-tt *{box-sizing:border-box!important}',
      '.vvj-tt .vvj-tt__kop{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 24px;margin:0 0 16px!important}',
      '.vvj-tt .vvj-tt__titel{font-family:inherit!important;font-size:28px!important;line-height:1.15!important;font-weight:700!important;color:#4caac9!important;margin:0!important;padding:0!important;text-transform:none!important;letter-spacing:0!important}',
      '.vvj-tt .vvj-tt__rechts{display:flex;align-items:center;gap:16px;margin-left:auto}',
      '.vvj-tt .vvj-tt__alles{font-size:16px!important;font-weight:700!important;color:#4caac9!important;text-decoration:none!important;border:0!important;box-shadow:none!important}',
      '.vvj-tt .vvj-tt__alles:hover{text-decoration:underline!important}',
      '.vvj-tt .vvj-tt__pijlen{display:flex;gap:8px}',
      '.vvj-tt .vvj-tt__pijl{display:flex!important;align-items:center;justify-content:center;width:44px!important;height:44px!important;min-width:0!important;margin:0!important;padding:0!important;border:2px solid #4caac9!important;border-radius:50%!important;background:#fff!important;color:#4caac9!important;cursor:pointer;box-shadow:none!important;transition:background .15s,color .15s}',
      '.vvj-tt .vvj-tt__pijl:hover:not(:disabled){background:#4caac9!important;color:#fff!important}',
      '.vvj-tt .vvj-tt__pijl:disabled{opacity:.35;cursor:default}',
      '.vvj-tt .vvj-tt__pijl svg{width:20px;height:20px;display:block}',
      '.vvj-tt .vvj-tt__lijst{--n:5.4;--gap:20px;display:flex!important;gap:var(--gap);overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x mandatory;scroll-behavior:smooth;scrollbar-width:none;list-style:none!important;margin:0!important;padding:4px 0 12px!important}',
      '.vvj-tt .vvj-tt__lijst::-webkit-scrollbar{display:none}',
      '.vvj-tt .vvj-tt__kaart{flex:0 0 calc((100% - (var(--n) - .4) * var(--gap)) / var(--n));scroll-snap-align:start;min-width:0;margin:0!important;padding:0!important;list-style:none!important}',
      '.vvj-tt .vvj-tt__kaart::before,.vvj-tt .vvj-tt__kaart::marker{content:none!important;display:none!important}',
      '.vvj-tt .vvj-tt__knop{display:block!important;width:100%!important;margin:0!important;padding:0!important;border:0!important;background:none!important;text-align:left!important;cursor:pointer;color:inherit!important;text-decoration:none!important;font:inherit!important;box-shadow:none!important}',
      '.vvj-tt .vvj-tt__beeld{position:relative;display:block;aspect-ratio:3/4;border-radius:16px;overflow:hidden;background:linear-gradient(150deg,#3aa0d8,#0b3a5b);box-shadow:0 4px 14px rgba(11,58,91,.10);transition:transform .2s,box-shadow .2s}',
      '.vvj-tt .vvj-tt__knop:hover .vvj-tt__beeld,.vvj-tt .vvj-tt__knop:focus-visible .vvj-tt__beeld{transform:translateY(-4px);box-shadow:0 12px 26px rgba(11,58,91,.18)}',
      '.vvj-tt .vvj-tt__knop:focus-visible{outline:none!important}',
      '.vvj-tt .vvj-tt__knop:focus-visible .vvj-tt__beeld{outline:3px solid #0b3a5b;outline-offset:2px}',
      '.vvj-tt .vvj-tt__foto{position:absolute!important;inset:0;width:100%!important;height:100%!important;max-width:none!important;margin:0!important;padding:0!important;object-fit:cover;border:0!important;border-radius:0!important}',
      '.vvj-tt .vvj-tt__play{position:absolute;left:50%;top:50%;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;background:rgba(255,255,255,.92);display:flex;align-items:center;justify-content:center;box-shadow:0 4px 16px rgba(0,0,0,.25);transition:transform .2s}',
      '.vvj-tt .vvj-tt__knop:hover .vvj-tt__play{transform:scale(1.08)}',
      '.vvj-tt .vvj-tt__play svg{width:24px;height:24px;margin-left:4px;display:block}',
      '.vvj-tt .vvj-tt__naam{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;margin:12px 2px 0!important;font-size:18px!important;line-height:1.35!important;font-weight:400!important;color:#0b2236!important}',
      '.vvj-tt .vvj-tt__meer .vvj-tt__beeld{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;color:#fff;text-align:center;padding:16px;font-weight:700;font-size:18px;line-height:1.3}',
      '.vvj-tt .vvj-tt__meer svg{width:44px;height:44px}',
      '@media (max-width:1000px){.vvj-tt .vvj-tt__lijst{--n:3.4}}',
      '@media (max-width:640px){.vvj-tt .vvj-tt__lijst{--n:2.2;--gap:14px}.vvj-tt .vvj-tt__titel{font-size:22px!important}.vvj-tt .vvj-tt__pijlen{display:none}.vvj-tt .vvj-tt__naam{font-size:15px!important}.vvj-tt .vvj-tt__play{width:52px;height:52px;margin:-26px 0 0 -26px}}',
      '.vvj-tt-modal{position:fixed;inset:0;z-index:2147483000;background:rgba(5,20,32,.82);display:flex;align-items:center;justify-content:center;padding:16px;font-family:Oxygen,system-ui,sans-serif}',
      '.vvj-tt-modal *{box-sizing:border-box}',
      '.vvj-tt-modal__doos{position:relative;display:flex;flex-direction:column;align-items:center;gap:12px}',
      '.vvj-tt-modal__speler{height:min(78vh,720px);aspect-ratio:9/16;max-width:calc(100vw - 32px);border-radius:16px;overflow:hidden;background:#000}',
      '.vvj-tt-modal__speler iframe{width:100%;height:100%;border:0;display:block}',
      '.vvj-tt-modal__sluit{position:absolute;top:-6px;right:-56px;width:44px;height:44px;border-radius:50%;border:0;background:#fff;color:#0b2236;font-size:26px;line-height:44px;cursor:pointer;padding:0}',
      '@media (max-width:640px){.vvj-tt-modal__sluit{top:-52px;right:0}}',
      '.vvj-tt-modal__link{display:inline-block;padding:10px 20px;border-radius:999px;background:#4caac9;color:#fff!important;font-weight:700;text-decoration:none!important;font-size:15px}'
    ].join('');
    document.head.appendChild(st);
  }

  var PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 4l15 8-15 8z" fill="#0b2236"/></svg>';
  var PIJL_L = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var PIJL_R = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var TT_LOGO = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#fff" d="M34.1 10.6A8.6 8.6 0 0 1 32 5h-6.3v25.3a5.3 5.3 0 1 1-3.7-5.1v-6.4a11.6 11.6 0 1 0 10 11.5V17.4a14.8 14.8 0 0 0 8.6 2.8v-6.3a8.6 8.6 0 0 1-6.5-3.3z"/></svg>';

  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function videoUrl(v){ return PROFIEL + '/' + (v.foto ? 'photo/' : 'video/') + v.id; }

  function openModal(v){
    var m = document.createElement('div');
    m.className = 'vvj-tt-modal'; m.setAttribute('role','dialog'); m.setAttribute('aria-modal','true'); m.setAttribute('aria-label', v.titel);
    m.innerHTML = '<div class="vvj-tt-modal__doos">' +
      '<button type="button" class="vvj-tt-modal__sluit" aria-label="Sluiten">&times;</button>' +
      '<div class="vvj-tt-modal__speler"><iframe src="https://www.tiktok.com/player/v1/' + esc(v.id) + '?autoplay=1&music_info=0&description=0&rel=0&native_context_menu=0&closed_caption=0" allow="autoplay; encrypted-media; fullscreen; picture-in-picture" allowfullscreen title="' + esc(v.titel) + '"></iframe></div>' +
      '<a class="vvj-tt-modal__link" href="' + esc(videoUrl(v)) + '" target="_blank" rel="noopener">Bekijk op TikTok</a>' +
      '</div>';
    var vorige = document.activeElement;
    function sluit(){ document.removeEventListener('keydown', toets); m.remove(); document.documentElement.style.overflow = ''; if (vorige && vorige.focus) vorige.focus(); }
    function toets(e){ if (e.key === 'Escape') sluit(); }
    m.addEventListener('click', function(e){ if (e.target === m) sluit(); });
    m.querySelector('.vvj-tt-modal__sluit').addEventListener('click', sluit);
    document.addEventListener('keydown', toets);
    document.documentElement.style.overflow = 'hidden';
    document.body.appendChild(m);
    m.querySelector('.vvj-tt-modal__sluit').focus();
  }

  function render(plek, data){
    var titel = plek.getAttribute('data-titel') || '';
    if (!titel || /^Video's: Goedkope vakanties/.test(titel)) titel = 'Nog meer leuke deals';
    var max = parseInt(plek.getAttribute('data-aantal'), 10) || 20;
    var vids = (data.videos || []).slice(0, max);
    var html = '<div class="vvj-tt"><div class="vvj-tt__kop"><h2 class="vvj-tt__titel">' + esc(titel) + '</h2>' +
      '<div class="vvj-tt__rechts"><a class="vvj-tt__alles" href="' + PROFIEL + '" target="_blank" rel="noopener">Volg ons op TikTok</a>' +
      '<div class="vvj-tt__pijlen"><button type="button" class="vvj-tt__pijl" data-r="-1" aria-label="Vorige filmpjes">' + PIJL_L + '</button>' +
      '<button type="button" class="vvj-tt__pijl" data-r="1" aria-label="Volgende filmpjes">' + PIJL_R + '</button></div></div></div><ul class="vvj-tt__lijst">';
    vids.forEach(function(v, i){
      var beeld = '<span class="vvj-tt__beeld"><img class="vvj-tt__foto" loading="lazy" alt="" src="' + BASIS + 'tiktok/' + esc(v.id) + '.jpg" onerror="this.remove()"><span class="vvj-tt__play">' + PLAY + '</span></span><span class="vvj-tt__naam">' + esc(v.titel) + '</span>';
      html += '<li class="vvj-tt__kaart">' + (v.foto
        ? '<a class="vvj-tt__knop" href="' + esc(videoUrl(v)) + '" target="_blank" rel="noopener">' + beeld + '</a>'
        : '<button type="button" class="vvj-tt__knop" data-i="' + i + '" aria-label="Speel filmpje af: ' + esc(v.titel) + '">' + beeld + '</button>') + '</li>';
    });
    html += '<li class="vvj-tt__kaart vvj-tt__meer"><a class="vvj-tt__knop" href="' + PROFIEL + '" target="_blank" rel="noopener"><span class="vvj-tt__beeld">' + TT_LOGO + '<span>Meer filmpjes op TikTok</span></span><span class="vvj-tt__naam">@vakantiedeals.voorjou</span></a></li>';
    html += '</ul></div>';
    plek.innerHTML = html;

    var lijst = plek.querySelector('.vvj-tt__lijst');
    var pijlen = plek.querySelectorAll('.vvj-tt__pijl');
    function stand(){
      pijlen[0].disabled = lijst.scrollLeft < 5;
      pijlen[1].disabled = lijst.scrollLeft + lijst.clientWidth >= lijst.scrollWidth - 5;
    }
    Array.prototype.forEach.call(pijlen, function(b){
      b.addEventListener('click', function(){ lijst.scrollBy({left: (+b.getAttribute('data-r')) * lijst.clientWidth * 0.85, behavior: 'smooth'}); });
    });
    lijst.addEventListener('scroll', stand, {passive: true});
    window.addEventListener('resize', stand);
    stand();
    lijst.addEventListener('click', function(e){
      var k = e.target.closest('button.vvj-tt__knop'); if (!k) return;
      openModal(vids[+k.getAttribute('data-i')]);
    });
  }

  function start(){
    var plekken = document.querySelectorAll('.vvj-tiktok:not([data-klaar])');
    if (!plekken.length) return;
    Array.prototype.forEach.call(plekken, function(p){ p.setAttribute('data-klaar', '1'); });
    fetch(BASIS + 'tiktok.json', {cache: 'no-cache'}).then(function(r){ return r.json(); }).then(function(data){
      Array.prototype.forEach.call(plekken, function(p){ render(p, data); });
    }).catch(function(){
      Array.prototype.forEach.call(plekken, function(p){ p.innerHTML = '<p style="font-family:Oxygen,sans-serif"><a href="' + PROFIEL + '" target="_blank" rel="noopener">Bekijk onze filmpjes op TikTok</a></p>'; });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
