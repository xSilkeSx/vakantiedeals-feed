/* Kopfoto: legt een echte foto over de blauwe banner (section.vvj-maandkop) op de bestemmings- en vertrekmaandpagina's.
   Wordt geladen door deals-blok.js, dus de pagina's zelf hoeven niet opnieuw geplakt te worden.
   De foto hoort bij het laatste deel van het adres: /bestemmingen/europa/spanje -> img/koppen/spanje.jpg,
   /vertrekmaand/maart-2027 -> img/koppen/maart.jpg. Bestaat er geen foto, dan blijft de banner blauw.
   Op de pagina's onder /vakanties en /dagje-uit staat de foto al in de geplakte code (style="...url(...)"), maar door een
   tikfout daarin (0%% in plaats van 0%) negeert de browser die; daar halen we het fotoadres uit die style.
   Nieuwe of andere foto: zet een liggende jpg van 1600x800 met die naam in docs/img/koppen. */
(function(){
  if (window.vvjKopFoto) return;
  window.vvjKopFoto = true;
  var BASIS = 'https://xsilkesx.github.io/vakantiedeals-feed/img/koppen/';
  var EIGEN = /url\(["']?(https:\/\/xsilkesx\.github\.io\/vakantiedeals-feed\/img\/[\w\/-]+\.jpg)["']?\)/;
  var delen = location.pathname.toLowerCase().split('/').filter(Boolean);
  var opNaam = delen[0] === 'bestemmingen' || delen[0] === 'vertrekmaand';

  function fotoAdres(kop){
    if (opNaam) {
      var naam = delen[delen.length - 1].replace(/-20\d\d$/, '');
      return /^[a-z0-9-]+$/.test(naam) ? BASIS + naam + '.jpg' : '';
    }
    var m = EIGEN.exec(kop.getAttribute('style') || '');
    return m && !kop.classList.contains('vvj-kerst') ? m[1] : '';
  }

  function start(){
    var kop = document.querySelector('.vvj-maandkop');
    var adres = kop && fotoAdres(kop);
    if (!adres) return;
    var img = new Image();
    img.alt = '';
    img.onload = function(){
      var st = document.createElement('style');
      st.textContent = '.vvj-maandkop.vvj-maandkop--echt{position:relative!important;isolation:isolate;overflow:hidden!important;padding:56px 32px!important;text-shadow:0 1px 4px rgba(0,0,0,.55)}' +
        '.vvj-maandkop--echt .vvj-kopfoto{position:absolute!important;inset:0;z-index:-1;margin:0!important;padding:0!important}' +
        '.vvj-maandkop--echt .vvj-kopfoto img{position:absolute!important;inset:0;display:block!important;width:100%!important;height:100%!important;max-width:none!important;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;object-fit:cover!important}' +
        '.vvj-maandkop--echt .vvj-kopfoto::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,26,38,.72) 0%,rgba(8,26,38,.5) 45%,rgba(8,26,38,.05) 85%)}' +
        '.vvj-maandkop--echt .vvj-maandkop__tekst{color:#fff!important}' +
        '.vvj-maandkop--echt .vvj-maandkop__links a{text-shadow:none!important}' +
        '@media(max-width:640px){.vvj-maandkop.vvj-maandkop--echt{padding:36px 18px!important}.vvj-maandkop--echt .vvj-kopfoto::after{background:rgba(8,26,38,.5)}}';
      document.head.appendChild(st);
      var laag = document.createElement('div');
      laag.className = 'vvj-kopfoto';
      laag.setAttribute('aria-hidden', 'true');
      laag.appendChild(img);
      kop.insertBefore(laag, kop.firstChild);
      kop.classList.add('vvj-maandkop--echt');
    };
    img.src = adres;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
