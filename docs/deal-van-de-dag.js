/* Deal van de dag: vult elk element met class "vdd" met docs/deal-van-de-dag.json.
   Onder de deal van de dag staan de 2 andere topdeals van die dag ("extra" in de json).
   Met ?datum=JJJJ-MM-DD in de link toont hij de deal van die dag uit het archief (docs/deal-van-de-dag/).
   Nieuwsbriefpagina: zet data-soort="nieuwsbrief" op het element. Met ?deal=<id> toont hij die deal uit de nieuwsbrief
   (docs/nieuwsbrief/deals/<id>.json), zonder ?deal= de nieuwste; daaronder alle eerdere nieuwsbriefdeals.
   Pagina 'Gezien op de socials': zet data-soort="social" op het element. Dan komt de deal uit docs/social-deal.json
   (de extra deal voor TikTok), met ?datum= die van een eerdere dag (docs/social-deal/). */
(function(){
var BASIS='https://xsilkesx.github.io/vakantiedeals-feed/';
var LOGOS={'vakantiedealsvoorjou':'vakantiedeals-voor-jou','prijsvrij':'prijsvrij','devakantiediscounter':'de-vakantiediscounter','vakantiediscounter':'de-vakantiediscounter','corendon':'corendon','sunweb':'sunweb','elizawashere':'eliza-was-here','dreizen':'d-reizen','bebsy':'bebsy','centerparcs':'center-parcs','landal':'landal','byjune':'by-june','beerzebulten':'beerze-bulten','zoweg':'zoweg','roompot':'roompot','bungalowspecials':'bungalowspecials','333travel':'333travel','reisknaller':'reisknaller','zoover':'zoover','vialuxury':'vialuxury'};
var MAANDEN=['januari','februari','maart','april','mei','juni','juli','augustus','september','oktober','november','december'];
var CSS='.vdd .vdd-oud{margin:0 0 18px!important;padding:12px 16px!important;border-radius:12px;background:#fff3d6;color:#6b4300;font-size:15px!important}.vdd .vdd-oud a{color:#2b7f9c!important;font-weight:700}.vdd .vdd-archief{margin:44px 0 0!important;padding:28px 0 0!important;border-top:1px solid #dbe6ee}.vdd .vdd-archief h2{font-family:inherit!important;font-size:26px!important;line-height:1.2!important;font-weight:700!important;color:#4caac9!important;margin:0 0 16px!important;padding:0!important}.vdd .vdd-raster{display:grid!important;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:16px;list-style:none!important;margin:0!important;padding:0!important}.vdd .vdd-raster li{margin:0!important;padding:0!important;list-style:none!important}.vdd .vdd-raster li::before,.vdd .vdd-raster li::marker{content:none!important;display:none!important}.vdd .vdd-kaart{display:flex!important;flex-direction:column;height:100%;border:1px solid #dbe6ee!important;border-radius:14px;overflow:hidden;background:#fff;color:#0b2236!important;text-decoration:none!important;box-shadow:0 4px 14px rgba(11,58,91,.06);transition:transform .2s,box-shadow .2s}.vdd .vdd-kaart:hover{transform:translateY(-3px);box-shadow:0 10px 22px rgba(11,58,91,.14)}.vdd .vdd-kaart__beeld{position:relative;height:130px;background:#e6eef4}.vdd .vdd-kaart__beeld img{position:absolute;inset:0;width:100%!important;height:100%!important;max-width:none!important;margin:0!important;object-fit:cover;border:0!important;border-radius:0!important}.vdd .vdd-kaart__datum{position:absolute;top:10px;left:10px;padding:5px 10px;border-radius:99px;background:#fff;color:#0b2236;font-size:12px;font-weight:700;line-height:1}.vdd .vdd-kaart__body{display:flex;flex-direction:column;gap:4px;padding:12px 14px 14px!important;flex:1}.vdd .vdd-kaart__titel{font-size:16px;font-weight:700;line-height:1.25;color:#111}.vdd .vdd-kaart__info{font-size:13px;color:#4d6577;line-height:1.35}.vdd .vdd-kaart__prijs{margin-top:auto;padding-top:6px;font-size:18px;font-weight:700;color:#4caac9}.vdd .vdd-kaart__prijs small{font-size:12px;color:#4d6577}.vdd .vdd-kaart--weg{opacity:.6}.vdd .vdd-meer{text-align:center;margin:18px 0 0!important}.vdd .vdd-ook{margin:40px 0 0!important;padding:28px 0 0!important;border-top:1px solid #dbe6ee}.vdd .vdd-ook h2{font-family:inherit!important;font-size:26px!important;line-height:1.2!important;font-weight:700!important;color:#4caac9!important;margin:0 0 16px!important;padding:0!important}.vdd .vdd-ook__raster{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}.vdd .vdd-ook .vdd-kaart__beeld{height:190px}.vdd .vdd-ook .vdd-kaart__titel{font-size:19px}.vdd .vdd-ook .vdd-kaart__info{font-size:14px}.vdd .vdd-ook__waarom{font-size:14px;font-weight:700;color:#2b7f9c;line-height:1.35}.vdd .vdd-ook__voet{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:auto;padding-top:8px}.vdd .vdd-ook__voet .vdd-kaart__prijs{margin:0;padding:0;font-size:22px}.vdd .vdd-ook__knop{display:inline-block;padding:9px 16px;border-radius:99px;background:#4caac9;color:#fff;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;white-space:nowrap}.vdd .vdd-ook .vdd-kaart{scroll-margin-top:90px}.vdd .vdd-ook .vdd-kaart.vdd-doel{box-shadow:0 0 0 4px #4caac9,0 10px 22px rgba(11,58,91,.14)}.vdd .vdd-ook .vdd-kaart__datum{background:#fff3d6;color:#9a5b00}@media(max-width:640px){.vdd .vdd-ook__raster{grid-template-columns:1fr}.vdd .vdd-raster{grid-template-columns:1fr 1fr;gap:10px}.vdd .vdd-kaart__beeld{height:95px}.vdd .vdd-kaart__titel{font-size:14px}}';
if(!document.getElementById('vdd-css2')){var st=document.createElement('style');st.id='vdd-css2';st.textContent=CSS;document.head.appendChild(st)}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function euro(n){return '\u20ac'+String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+',-'}
function datum(iso){var p=String(iso).split('-');return (+p[2])+' '+MAANDEN[+p[1]-1]+' '+p[0]}
function icoon(pad){return '<svg viewBox="0 0 24 24" fill="none" stroke="#4caac9" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+pad+'</svg>'}
var I={dagen:'<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',eten:'<path d="M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 21V3c-2.5 1.5-3.5 4-3.5 8h3.5"/>',vlucht:'<path d="M21 15.5l-8-5V5a1.5 1.5 0 0 0-3 0v5.5l-8 5v2l8-2.5V20l-2.5 1.5V23L12 22l4.5 1v-1.5L14 20v-5l7 2.5z"/>',plaats:'<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'};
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
  function linkAttr(d){ var link = d && d.link; return window.vvjUit ? window.vvjUit.attr(d) : ' href="' + esc(link) + '"'; }
function nlDatum(){var d=new Date();return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)}
var vandaag=nlDatum();
/* Korte link (Silke 20-12, voor Facebook): ?20-12 = de deals van 20 december, ?20-12-2 = daarvan deal 2.
   Het jaar is het laatste jaar waarin die dag niet in de toekomst ligt. */
var kort=(function(){var m=/^\?(\d{1,2})-(\d{1,2})(?:-([23]))?$/.exec(location.search);if(!m)return null;
  var dm=('0'+m[2]).slice(-2)+'-'+('0'+m[1]).slice(-2),j=+vandaag.slice(0,4),iso=j+'-'+dm;if(iso>vandaag)iso=(j-1)+'-'+dm;
  return {datum:iso,nr:m[3]||null}})();
var gekozen=kort?kort.datum:(function(){var m=/[?&]datum=(\d{4}-\d{2}-\d{2})/.exec(location.search);return m&&m[1]<=vandaag?m[1]:null})();
var nbDeal=(function(){var m=/[?&]deal=([0-9a-z-]{6,40})/i.exec(location.search);return m?m[1]:null})();
var NB=!!(nbDeal||document.querySelector('.vdd[data-soort="nieuwsbrief"]'));
var SOC=!NB&&!!document.querySelector('.vdd[data-soort="social"]');
var MAPJE=SOC?'social-deal':'deal-van-de-dag';
function hier(){return location.pathname}
function archiefHtml(lijst,toonDatum,toonId){
  var rest=lijst.filter(function(a){return toonId?a.id!==toonId:a.datum!==toonDatum});
  if(!rest.length)return '';
  var kaarten=rest.map(function(a,i){
    var weg=a.vertrek&&a.vertrek<vandaag;
    return '<li'+(i>=12?' class="vdd-extra" hidden':'')+'><a class="vdd-kaart'+(weg?' vdd-kaart--weg':'')+'" href="'+hier()+(a.id?'?deal='+esc(a.id):'?datum='+esc(a.datum))+'" target="_top">'+
      '<span class="vdd-kaart__beeld"><img src="'+esc(a.foto)+'" alt="" loading="lazy" onerror="this.remove()"><span class="vdd-kaart__datum">'+(a.datum===vandaag?'Vandaag':datum(a.datum))+'</span></span>'+
      '<span class="vdd-kaart__body"><span class="vdd-kaart__titel">'+esc(a.titel)+'</span><span class="vdd-kaart__info">'+esc(a.plaats)+(a.plaats!==a.land?', '+esc(a.land):'')+(a.dagen?' &middot; '+esc(a.dagen)+' dagen':'')+(a.verzorging?' &middot; '+esc(a.verzorging):'')+'</span>'+
      '<span class="vdd-kaart__prijs">'+(a.vanaf?'<small>vanaf</small> ':'')+euro(a.prijs)+' <small>'+(a.zonder_pp?'':'p.p.')+(weg?' &middot; vertrokken':'')+'</small></span></span></a></li>';
  }).join('');
  return '<section class="vdd-archief"><h2>'+(NB?'Eerdere deals uit de nieuwsbrief':SOC?'Eerder gezien op onze socials':'Eerdere deals van de dag')+'</h2><ul class="vdd-raster">'+kaarten+'</ul>'+
    (rest.length>12?'<p class="vdd-meer"><a href="#" class="vdd-knop vdd-toonmeer">Toon alle '+rest.length+' deals</a></p>':'')+'</section>';
}
function ookHtml(j){
  var ex=(j.extra||[]).filter(function(e){return e&&e.deal});
  if(!ex.length)return '';
  var oud=j.datum<vandaag;
  var kaarten=ex.map(function(e,i){
    var d=e.deal,t=e.teksten||{},naam=d.hotel||d.titel,plaats=d.plaats||d.land,weg=d.vertrek&&d.vertrek<vandaag;
    return '<a id="deal-'+(i+2)+'" class="vdd-kaart'+(weg?' vdd-kaart--weg':'')+'" '+linkAttr(d)+' target="_blank" rel="sponsored nofollow noopener">'+
      '<span class="vdd-kaart__beeld"><img src="'+esc(d.foto)+'" alt="'+esc(naam)+'" loading="lazy" onerror="this.remove()"><span class="vdd-kaart__datum">\u2b50 Topdeal '+(i+2)+'</span></span>'+
      '<span class="vdd-kaart__body"><span class="vdd-kaart__titel">'+esc(naam)+' '+new Array((d.sterren||0)+1).join('\u2605')+'</span>'+
      '<span class="vdd-kaart__info">'+esc(plaats)+(plaats!==d.land?', '+esc(d.land):'')+' &middot; '+esc(d.dagen)+' dagen'+(d.verzorging?' &middot; '+esc(d.verzorging):'')+(d.vertrek?' &middot; vertrek '+datum(d.vertrek):'')+(d.luchthaven?' &middot; incl. vlucht vanaf '+esc(d.luchthaven):' &middot; incl. vluchten')+'</span>'+
      (t.waarom?'<span class="vdd-ook__waarom">'+esc(t.waarom)+'</span>':'')+
      '<span class="vdd-ook__voet"><span class="vdd-kaart__prijs">'+(d.vanaf?'<small>vanaf</small> ':'')+euro(d.prijs)+' <small>p.p.'+(weg?' &middot; vertrokken':'')+'</small></span><span class="vdd-ook__knop">Bekijk deze deal</span></span></span></a>';
  }).join('');
  return '<section class="vdd-ook"><h2>'+(oud?'Ook uitgelicht op '+datum(j.datum):'Nog '+ex.length+' topdeal'+(ex.length>1?'s':'')+' van vandaag')+'</h2><div class="vdd-ook__raster">'+kaarten+'</div></section>';
}
/* Met #deal-2 of #deal-3 in de link scrolt de pagina meteen naar die topdeal. */
function naarAnker(el){
  var m=/^#deal-(\d)$/.exec(location.hash||'');var nr=m?m[1]:(kort&&kort.nr);if(!nr)return;
  var doel=el.querySelector('#deal-'+nr);if(!doel)return;
  doel.classList.add('vdd-doel');
  var spring=function(){doel.scrollIntoView({block:'start'})};
  spring();setTimeout(spring,600);setTimeout(spring,1500);
}
function toon(el,j){
  var d=j.deal,t=j.teksten,naam=d.hotel||d.titel,plaats=d.plaats||d.land;
  var a='<a'+linkAttr(d)+' target="_blank" rel="sponsored nofollow noopener"';
  var logo=LOGOS[String(d.aanbieder||'').toLowerCase().replace(/[^a-z0-9]/g,'')];
  var feiten='<li>'+icoon(I.plaats)+'<span>'+esc(plaats)+(plaats!==d.land?', '+esc(d.land):'')+'</span></li>'+
    (d.dagen?'<li>'+icoon(I.dagen)+'<span><b>'+esc(d.dagen)+' dagen</b>'+(d.vertrek?', vertrek '+datum(d.vertrek):(d.vanaf?', vertrekdatum kies je zelf':''))+'</span></li>':(d.vanaf?'<li>'+icoon(I.dagen)+'<span>Datum kies je zelf</span></li>':''))+
    (d.verzorging?'<li>'+icoon(I.eten)+'<span>'+esc(d.verzorging)+'</span></li>':'')+
    (d.vlucht===false?'':'<li>'+icoon(I.vlucht)+'<span>Incl. vluchten'+(d.luchthaven?' vanaf <b>'+esc(d.luchthaven)+'</b>':'')+'</span></li>');
  var oud=j.datum<vandaag,weg=d.vertrek&&d.vertrek<vandaag,nb=!!j.nieuwsbrief;
  var h=(nb?(weg?'<p class="vdd-oud">Deze reis is inmiddels vertrokken. <a href="'+hier()+'" target="_top">Bekijk de deal van vandaag &rarr;</a></p>':''):oud?'<p class="vdd-oud">'+(SOC?'Deze deal stond op '+datum(j.datum)+' op onze socials':'Dit was de deal van de dag op '+datum(j.datum))+'. '+(weg?'Deze reis is inmiddels vertrokken. ':'Prijs en beschikbaarheid kunnen sindsdien veranderd zijn. ')+'<a href="'+hier()+'" target="_top">Bekijk de deal van vandaag &rarr;</a></p>':'')+
    (nb?'<p class="vdd-label">\ud83d\udc8c Uit onze nieuwsbrief &middot; '+datum(j.datum)+'</p>':(SOC?'<p class="vdd-label">\ud83d\udcf1 Gezien op de socials &middot; ':'<p class="vdd-label">\u2b50 Deal van de dag &middot; ')+(oud?datum(j.datum):esc(j.datum_tekst))+'</p>')+
    '<h1 class="vdd-titel">'+esc(naam)+' | '+(d.dagen?esc(d.dagen)+' dagen naar ':'')+esc(plaats)+'</h1>'+
    '<h2 class="vdd-prijskop">'+(d.vanaf?'vanaf ':'')+euro(d.prijs)+(d.zonder_pp?'':' p.p.')+(d.oud&&d.oud>d.prijs?'<s>'+euro(d.oud)+'</s>':'')+'</h2>'+
    '<div class="vdd-top">'+a+' class="vdd-foto"><img src="'+esc(d.foto)+'" alt="'+esc(naam)+'" loading="eager">'+(d.korting?'<em class="vdd-korting">-'+esc(d.korting)+'%</em>':'')+'<span>Bekijk deze deal &rarr;</span></a>'+
    '<div><h2 class="vdd-naam">'+esc(naam)+'</h2><p class="vdd-sterren" aria-label="'+esc(d.sterren)+' sterren">'+new Array((d.sterren||0)+1).join('\u2605')+'</p>'+
    '<ul class="vdd-feiten">'+feiten+'</ul><p class="vdd-waarom">'+esc(t.waarom)+'</p></div></div>'+
    '<div class="vdd-midden"><div><p class="vdd-groot">'+(d.vanaf?'vanaf ':'')+euro(d.prijs)+(d.zonder_pp?'':' p.p.')+'</p><p class="vdd-sub">'+(d.dagen?esc(d.dagen)+' dagen naar ':'Naar ')+esc(plaats)+'!</p>'+a+' class="vdd-knop">Bekijk deze aanbieding</a></div>'+
    '<div><p class="vdd-gespot">Deal gespot bij '+a+'>'+esc(d.aanbieder)+'</a></p>'+(logo?a+'><img class="vdd-logo" src="'+BASIS+'logos/'+logo+'.png" alt="'+esc(d.aanbieder)+'" onerror="this.remove()"></a>':'')+
    a+' class="vdd-knop">'+icoon(I.dagen).replace('#4caac9','#fff')+'Meer data</a></div></div>'+
    '<div class="vdd-blok"><h3>Accommodatie</h3><p>'+esc(t.accommodatie)+'</p></div>'+
    '<div class="vdd-blok"><h3>Vervoer</h3><p>'+esc(t.vervoer)+'</p></div>'+
    '<div class="vdd-blok"><h3>Jouw bestemming: '+esc(plaats)+'</h3><p>'+esc(t.bestemming)+'</p></div>'+
    '<div class="vdd-blok"><h3>Boeken?</h3><p>'+esc(t.boeken)+'</p></div>'+
    '<p class="vdd-eind">'+a+' class="vdd-knop">Bekijk deze aanbieding</a></p>'+
    (nb||SOC?'':ookHtml(j))+
    (nb?'<p class="vdd-stand">Prijs gecontroleerd op '+datum(j.datum)+' bij '+esc(d.aanbieder)+'. Prijs en beschikbaarheid kunnen daarna veranderen.</p>'
       :'<p class="vdd-stand">Elke dag een nieuwe '+(SOC?'deal op onze socials':'deal van de dag')+'. Prijs gecontroleerd op '+(oud?datum(j.datum):esc(j.datum_tekst))+'.</p>')+
    archiefHtml(archief,nb?null:j.datum,nb?j.id:null);
  el.innerHTML=h;
  naarAnker(el);
  var knop=el.querySelector('.vdd-toonmeer');
  if(knop)knop.addEventListener('click',function(e){e.preventDefault();el.querySelectorAll('.vdd-extra').forEach(function(li){li.hidden=false});knop.parentNode.remove()});
}
function plekken(){return Array.prototype.slice.call(document.querySelectorAll('.vdd')).filter(function(e){return !e.getAttribute('data-klaar')})}
var data=null,fout=false,pogingen=0,archief=[];
function vul(){
  plekken().forEach(function(el){
    if(data){try{toon(el,data);el.setAttribute('data-klaar','1')}catch(e){el.innerHTML='<div class="vdd-laden">De deal kon even niet getoond worden.</div>';el.setAttribute('data-klaar','1')}}
    else if(fout){el.innerHTML='<div class="vdd-laden">De deal kon even niet geladen worden. Probeer het straks opnieuw.</div>'}
  });
  if((data||fout)&&plekken().length&&++pogingen<40)setTimeout(vul,250);
}
function haal(pad){return fetch(BASIS+pad+'?d='+vandaag).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()})}
var nbLijst=NB?haal('nieuwsbrief/deals/archief.json').then(function(a){return a.deals||[]},function(){return []}):null;
var hoofd=NB?nbLijst.then(function(l){var id=nbDeal||(l[0]&&l[0].id);if(!id)throw new Error('leeg');return haal('nieuwsbrief/deals/'+id+'.json').then(function(j){j.id=id;return j})}):gekozen?haal(MAPJE+'/'+gekozen+'.json').catch(function(){return haal(MAPJE+'.json')}):haal(MAPJE+'.json');
Promise.all([hoofd,NB?nbLijst:haal(MAPJE+'/archief.json').then(function(a){return a.dagen||[]},function(){return []})])
  .then(function(r){metUit(function(){archief=r[1];data=r[0];vul()})}).catch(function(){fout=true;vul()});
/* JouwWeb kan het blok later in de pagina zetten: blijf even kijken of er een lege plek bij komt */
var t=0;(function kijk(){if(data||fout)vul();if(++t<40)setTimeout(kijk,250)})();
})();
