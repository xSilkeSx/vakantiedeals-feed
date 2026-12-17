/* Overzichtspagina docs/deal-overzicht.html: alle deals van de dag + TikTok-deals uit docs/deal-overzicht.json,
   met per deal de aanbieder en de pagina op de site van de aanbieder waar de link naartoe gaat. */
(function(){
var MAANDEN=['jan','feb','mrt','apr','mei','jun','jul','aug','sep','okt','nov','dec'];
var data=[],aanbieder='';
function $(id){return document.getElementById(id)}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function euro(n){return n==null?'':'\u20ac'+String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+',-'}
function datum(iso){var p=iso.split('-');return (+p[2])+' '+MAANDEN[+p[1]-1]+' '+p[0]}
function kort(url){return url.replace(/^https?:\/\/(www\.)?/,'').replace(/[?#].*$/,'')}
function tellers(lijst){
  var n={};lijst.forEach(function(r){n[r.aanbieder]=(n[r.aanbieder]||0)+1});
  var namen=Object.keys(n).sort(function(a,b){return n[b]-n[a]});
  $('tellers').innerHTML=namen.map(function(a){return '<button type="button" class="teller'+(a===aanbieder?' aan':'')+'" data-a="'+esc(a)+'"><b>'+n[a]+'</b><span>'+esc(a)+'</span></button>'}).join('');
}
function toon(){
  var soort=$('f-soort').value,zoek=$('f-zoek').value.trim().toLowerCase();
  var lijst=data.filter(function(r){
    if(soort&&r.soort!==soort)return false;
    if(zoek&&(r.hotel+' '+r.plaats+' '+r.land).toLowerCase().indexOf(zoek)<0)return false;
    return true});
  tellers(lijst);
  if(aanbieder)lijst=lijst.filter(function(r){return r.aanbieder===aanbieder});
  var vorige='';
  $('rijen').innerHTML=lijst.length?lijst.map(function(r){
    var nieuw=r.datum!==vorige;vorige=r.datum;
    var tik=r.soort==='TikTok-deal';
    return '<tr'+(nieuw?' class="nieuwe-dag"':'')+'><td class="datum">'+(nieuw?datum(r.datum):'')+'</td>'+
      '<td><span class="soort'+(tik?' tiktok':'')+'">'+(tik?'TikTok-deal':'Deal van de dag '+r.nr)+'</span></td>'+
      '<td><div class="hotel">'+esc(r.hotel)+'</div><div class="klein">'+esc([r.plaats,r.land].filter(Boolean).join(', '))+'</div></td>'+
      '<td class="prijs">'+euro(r.prijs)+(r.dagen?'<div class="klein">'+r.dagen+' dagen</div>':'')+'</td>'+
      '<td><b>'+esc(r.aanbieder)+'</b></td>'+
      '<td class="url">'+(r.aanbieder_pagina?'<a href="'+esc(r.aanbieder_pagina)+'" target="_blank" rel="noopener nofollow">'+esc(kort(r.aanbieder_pagina))+'</a>':'onbekend')+'</td>'+
      '<td><a href="'+esc(r.onze_pagina)+'" target="_blank" rel="noopener">bekijk</a></td></tr>';
  }).join(''):'<tr><td colspan="7" class="leeg">Geen deals gevonden.</td></tr>';
}
fetch('deal-overzicht.json?'+Date.now()).then(function(r){return r.json()}).then(function(j){
  data=j.deals||[];
  var namen={};data.forEach(function(r){namen[r.aanbieder]=1});
  $('f-aanbieder').innerHTML='<option value="">Alle aanbieders</option>'+Object.keys(namen).sort().map(function(a){return '<option>'+esc(a)+'</option>'}).join('');
  var dagen={};data.forEach(function(r){dagen[r.datum]=1});
  $('sub').innerHTML=data.length+' deals op '+Object.keys(dagen).length+' dagen. Wordt elke ochtend automatisch bijgewerkt. '+
    '<a href="deal-overzicht.csv" download>Download als Excel-bestand (CSV)</a>';
  toon();
}).catch(function(){$('sub').textContent='Het overzicht kon niet geladen worden.'});
$('f-soort').onchange=toon;$('f-zoek').oninput=toon;
$('f-aanbieder').onchange=function(){aanbieder=this.value;toon()};
$('tellers').onclick=function(e){var b=e.target.closest('.teller');if(!b)return;
  aanbieder=aanbieder===b.dataset.a?'':b.dataset.a;$('f-aanbieder').value=aanbieder;toon()};
})();
