/* PropertyTaxFigure calculators. Config comes from <script type="application/json" id="calc-data">. */
(function(){
  var el=document.getElementById('calc-data'); if(!el) return;
  var cfg=JSON.parse(el.textContent);
  var $=function(id){return document.getElementById(id)};
  var usd=function(n){return '$'+Math.round(n).toLocaleString('en-US')};
  var pct=function(n){return n.toFixed(2)+'%'};
  var num=function(v){v=String(v||'').replace(/[^0-9.]/g,'');return v?parseFloat(v):0};

  function fmtInput(e){
    var t=e.target, pos=t.value.length-t.selectionStart, n=num(t.value);
    t.value=n?Math.round(n).toLocaleString('en-US'):'';
    try{var p=t.value.length-pos;t.setSelectionRange(p,p)}catch(_){}
  }

  function runState(){ // national: value x state effective rate
    var v=num($('pt-value').value), s=cfg.states[$('pt-state').value];
    if(!s){return}
    var yr=v*s.rate/100;
    $('o-big').textContent=v?usd(yr):'$0';
    $('o-sub').textContent='a year in '+s.name+' at its '+pct(s.rate)+' effective rate';
    $('o-month').textContent=usd(yr/12);
    $('o-rate').textContent=pct(s.rate);
    $('o-rank').textContent=s.rank?('#'+s.rank+' of 50'):'—';
    $('o-us').textContent=usd(v*cfg.us_rate/100);
    var link=$('o-link'); if(link){ if(s.url){link.href=s.url;link.textContent='Detailed '+s.name+' calculator →';link.hidden=false}else{link.hidden=true} }
  }

  function runCA(){ // California: Prop 13 base 1% + voter-approved add-on, minus homeowners' exemption
    var v=num($('pt-value').value), c=cfg.counties[$('pt-county').value];
    var exempt=$('pt-hoe').checked?cfg.hoe:0;
    var addon=num($('pt-addon').value);
    var taxable=Math.max(0,v-exempt);
    var base=taxable*cfg.base_rate/100, extra=taxable*addon/100, total=base+extra;
    $('o-big').textContent=v?usd(total):'$0';
    $('o-sub').textContent='a year at '+pct(cfg.base_rate+addon)+' of '+usd(taxable)+' taxable value';
    $('o-month').textContent=usd(total/12);
    $('o-inst').textContent=usd(total/2);
    $('o-base').textContent=usd(base);
    $('o-extra').textContent=usd(extra);
    $('o-hoe').textContent=exempt?('−'+usd(exempt*(cfg.base_rate+addon)/100)):'$0';
    if(c){
      $('o-county').textContent=usd(c.tax)+(c.capped?'+':'');
      $('o-cname').textContent=c.name+' median bill';
    }
  }


  function runGen(){ // generic: several rate fields, exemptions that apply to some of them; falls back to county effective rate
    var v=num($('pt-value').value), c=cfg.counties[$('pt-county').value];
    var yr=$('pt-year')?$('pt-year').value:null;
    var ex={}; cfg.exemptions.forEach(function(x){
      var box=$('ex-'+x.id), on=(x.auto?true:(box&&box.checked))&&(!x.needs||($('ex-'+x.needs)||{}).checked)&&(!x.years||x.years.indexOf(yr)>-1);
      var ck=$('pt-county').value, amt=0;
      if(on){ amt = x.band ? Math.max(0,Math.min(v,x.band[1])-x.band[0]) : ((x.by_county&&x.by_county[ck]!==undefined)?x.by_county[ck]:x.amount); }
      ex[x.id]=amt;
    });
    var total=0, used=false, rows='';
    var base=v*((cfg.county_factor&&cfg.county_factor[$('pt-county').value])||cfg.value_factor||1);
    cfg.rates.forEach(function(r){
      var raw=num($('rt-'+r.id).value); if(!raw) return; used=true;
      var rate=r.unit==='mills'?raw/10:raw;
      (cfg.addons||[]).forEach(function(a){ var b=$('ad-'+a.id); if(b&&b.checked&&a.applies===r.id) rate+=a.pct; });
      var off=0; cfg.exemptions.forEach(function(x){ if(!x.credit&&x.applies.indexOf(r.id)>-1) off+=ex[x.id]; });
      var taxable=Math.max(0,base-off), t=taxable*rate/100; total+=t;
      var shown=r.unit==='mills'?(Math.round(rate*100)/10)+' mills':rate+'%';
      rows+='<div><dt>'+r.short+' ('+shown+' on '+usd(taxable)+')</dt><dd>'+usd(t)+'</dd></div>';
    });
    var cred=0; cfg.exemptions.forEach(function(x){ if(x.credit&&ex[x.id]) cred+=ex[x.id]; });
    if(used&&cred){ var cr=Math.min(cred,total); total-=cr; rows+='<div><dt>Deductions from the bill</dt><dd>−'+usd(cr)+'</dd></div>'; }
    var quick=c? v*c.rate/100 : 0;
    var big=used?total:quick;
    $('o-big').textContent=v?usd(big):'$0';
    $('o-sub').textContent=used?'a year using your rates and exemptions':('a year at '+(c?c.name:'the county')+"'s typical "+(c?pct(c.rate):'')+' effective rate');
    $('o-month').textContent=usd(big/12);
    $('o-rows').innerHTML=rows;
    $('o-quick').textContent=usd(quick);
    $('o-cname').textContent=(c?c.name:'County')+' typical estimate';
    $('o-county').textContent=c?usd(c.tax)+(c.capped?'+':''):'';
    $('o-cmed').textContent=(c?c.name:'County')+' median bill';
    $('o-hint').hidden=used;
  }

  var run=cfg.mode==='ca'?runCA:(cfg.mode==='gen'?runGen:runState);
  ['pt-value','pt-addon'].forEach(function(id){var i=$(id); if(i){i.addEventListener('input',function(e){if(id==='pt-value')fmtInput(e);run()})}});
  ['pt-state','pt-county','pt-hoe','pt-year'].forEach(function(id){var i=$(id); if(i){i.addEventListener('change',run)}});
  document.querySelectorAll('[id^="rt-"]').forEach(function(i){i.addEventListener('input',run)});
  document.querySelectorAll('[id^="ex-"],[id^="ad-"]').forEach(function(i){i.addEventListener('change',run)});
  run();

  // consent message link
  var cmp=document.getElementById('cmp-link');
  if(cmp){cmp.addEventListener('click',function(e){e.preventDefault();window.googlefc=window.googlefc||{};googlefc.callbackQueue=googlefc.callbackQueue||[];googlefc.callbackQueue.push(function(){googlefc.showRevocationMessage()})})}
})();
/* sortable tables */
(function(){
  document.querySelectorAll('table.sortable').forEach(function(t){
    t.querySelectorAll('th').forEach(function(th,i){
      th.style.cursor='pointer'; th.setAttribute('role','button'); th.tabIndex=0; th.title='Sort';
      var dir=1;
      function go(){
        var b=t.tBodies[0], rows=[].slice.call(b.rows);
        rows.sort(function(a,c){
          var x=a.cells[i].textContent, y=c.cells[i].textContent;
          var nx=parseFloat(x.replace(/[^0-9.]/g,'')), ny=parseFloat(y.replace(/[^0-9.]/g,''));
          return (isNaN(nx)||isNaN(ny)? x.localeCompare(y) : nx-ny)*dir;
        });
        rows.forEach(function(r){b.appendChild(r)}); dir=-dir;
      }
      th.addEventListener('click',go); th.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}});
    });
  });
})();
