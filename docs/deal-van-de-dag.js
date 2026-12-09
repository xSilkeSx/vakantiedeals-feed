/* Deal van de dag: vult elk element met class "vdd" met docs/deal-van-de-dag.json. */
(function(){
var BASIS='https://xsilkesx.github.io/vakantiedeals-feed/';
var LOGOS={'vakantiedealsvoorjou':'vakantiedeals-voor-jou','prijsvrij':'prijsvrij','devakantiediscounter':'de-vakantiediscounter','vakantiediscounter':'de-vakantiediscounter','corendon':'corendon','sunweb':'sunweb','elizawashere':'eliza-was-here','dreizen':'d-reizen','bebsy':'bebsy','centerparcs':'center-parcs','landal':'landal','byjune':'by-june','beerzebulten':'beerze-bulten','zoweg':'zoweg','roompot':'roompot','bungalowspecials':'bungalowspecials','333travel':'333travel','reisknaller':'reisknaller','zoover':'zoover','vialuxury':'vialuxury'};
var MAANDEN=['januari','februari','maart','april','mei','juni','juli','augustus','september','oktober','november','december'];
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function euro(n){return '\u20ac'+String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+',-'}
function datum(iso){var p=String(iso).split('-');return (+p[2])+' '+MAANDEN[+p[1]-1]+' '+p[0]}
function icoon(pad){return '<svg viewBox="0 0 24 24" fill="none" stroke="#4caac9" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+pad+'</svg>'}
var I={dagen:'<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',eten:'<path d="M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 21V3c-2.5 1.5-3.5 4-3.5 8h3.5"/>',vlucht:'<path d="M21 15.5l-8-5V5a1.5 1.5 0 0 0-3 0v5.5l-8 5v2l8-2.5V20l-2.5 1.5V23L12 22l4.5 1v-1.5L14 20v-5l7 2.5z"/>',plaats:'<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'};
function toon(el,j){
  var d=j.deal,t=j.teksten,link=esc(d.link),naam=d.hotel||d.titel,plaats=d.plaats||d.land;
  var a='<a href="'+link+'" target="_blank" rel="sponsored noopener"';
  var logo=LOGOS[String(d.aanbieder||'').toLowerCase().replace(/[^a-z0-9]/g,'')];
  var feiten='<li>'+icoon(I.plaats)+'<span>'+esc(plaats)+(plaats!==d.land?', '+esc(d.land):'')+'</span></li>'+
    '<li>'+icoon(I.dagen)+'<span><b>'+esc(d.dagen)+' dagen</b>'+(d.vertrek?', vertrek '+datum(d.vertrek):'')+'</span></li>'+
    (d.verzorging?'<li>'+icoon(I.eten)+'<span>'+esc(d.verzorging)+'</span></li>':'')+
    '<li>'+icoon(I.vlucht)+'<span>Incl. vluchten'+(d.luchthaven?' vanaf <b>'+esc(d.luchthaven)+'</b>':'')+'</span></li>';
  var h='<p class="vdd-label">\u2b50 Deal van de dag &middot; '+esc(j.datum_tekst)+'</p>'+
    '<h1 class="vdd-titel">'+esc(naam)+' | '+esc(d.dagen)+' dagen naar '+esc(plaats)+'</h1>'+
    '<h2 class="vdd-prijskop">'+euro(d.prijs)+' p.p.'+(d.oud&&d.oud>d.prijs?'<s>'+euro(d.oud)+'</s>':'')+'</h2>'+
    '<div class="vdd-top">'+a+' class="vdd-foto"><img src="'+esc(d.foto)+'" alt="'+esc(naam)+'" loading="eager">'+(d.korting?'<em class="vdd-korting">-'+esc(d.korting)+'%</em>':'')+'<span>Bekijk deze deal &rarr;</span></a>'+
    '<div><h2 class="vdd-naam">'+esc(naam)+'</h2><p class="vdd-sterren" aria-label="'+esc(d.sterren)+' sterren">'+new Array((d.sterren||0)+1).join('\u2605')+'</p>'+
    '<ul class="vdd-feiten">'+feiten+'</ul><p class="vdd-waarom">'+esc(t.waarom)+'</p></div></div>'+
    '<div class="vdd-midden"><div><p class="vdd-groot">'+euro(d.prijs)+' p.p.</p><p class="vdd-sub">'+esc(d.dagen)+' dagen naar '+esc(plaats)+'!</p>'+a+' class="vdd-knop">Bekijk deze aanbieding</a></div>'+
    '<div><p class="vdd-gespot">Deal gespot bij '+a+'>'+esc(d.aanbieder)+'</a></p>'+(logo?a+'><img class="vdd-logo" src="'+BASIS+'logos/'+logo+'.png" alt="'+esc(d.aanbieder)+'" onerror="this.remove()"></a>':'')+
    a+' class="vdd-knop">'+icoon(I.dagen).replace('#4caac9','#fff')+'Meer data</a></div></div>'+
    '<div class="vdd-blok"><h3>Accommodatie</h3><p>'+esc(t.accommodatie)+'</p></div>'+
    '<div class="vdd-blok"><h3>Vervoer</h3><p>'+esc(t.vervoer)+'</p></div>'+
    '<div class="vdd-blok"><h3>Jouw bestemming: '+esc(plaats)+'</h3><p>'+esc(t.bestemming)+'</p></div>'+
    '<div class="vdd-blok"><h3>Boeken?</h3><p>'+esc(t.boeken)+'</p></div>'+
    '<p class="vdd-eind">'+a+' class="vdd-knop">Bekijk deze aanbieding</a></p>'+
    '<p class="vdd-stand">Elke dag een nieuwe deal van de dag. Prijs gecontroleerd op '+esc(j.datum_tekst)+'.</p>';
  el.innerHTML=h;
}
function plekken(){return Array.prototype.slice.call(document.querySelectorAll('.vdd')).filter(function(e){return !e.getAttribute('data-klaar')})}
var data=null,fout=false,pogingen=0;
function vul(){
  plekken().forEach(function(el){
    if(data){try{toon(el,data);el.setAttribute('data-klaar','1')}catch(e){el.innerHTML='<div class="vdd-laden">De deal van de dag kon even niet getoond worden.</div>';el.setAttribute('data-klaar','1')}}
    else if(fout){el.innerHTML='<div class="vdd-laden">De deal van de dag kon even niet geladen worden. Probeer het straks opnieuw.</div>'}
  });
  if((data||fout)&&plekken().length&&++pogingen<40)setTimeout(vul,250);
}
var vandaag=new Date().toISOString().slice(0,10);
fetch(BASIS+'deal-van-de-dag.json?d='+vandaag).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(j){data=j;vul()}).catch(function(){fout=true;vul()});
/* JouwWeb kan het blok later in de pagina zetten: blijf even kijken of er een lege plek bij komt */
var t=0;(function kijk(){if(data||fout)vul();if(++t<40)setTimeout(kijk,250)})();
})();
