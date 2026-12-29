(function(){
  // Click-to-play music: the Apple Music player loads only after a click. No autoplay.
  document.querySelectorAll('.player').forEach(function(p){
    var b=p.querySelector('.btn-play'); if(!b) return;
    b.addEventListener('click',function(){
      var f=document.createElement('iframe');
      f.src=p.dataset.embed; f.title='Plastecene Terrain';
      f.setAttribute('allow','encrypted-media; fullscreen');
      f.setAttribute('sandbox','allow-forms allow-popups allow-same-origin allow-scripts allow-top-navigation-by-user-activation');
      b.replaceWith(f);
    });
  });

  // Telegram has no prefilled text for chats: copy the message so the buyer can paste it.
  document.querySelectorAll('a[data-copy]').forEach(function(a){
    a.addEventListener('click',function(){
      if(navigator.clipboard) navigator.clipboard.writeText(a.dataset.copy).catch(function(){});
    });
  });

  // Register interest (on-hold items): dialog with a short form.
  document.querySelectorAll('[data-open]').forEach(function(b){
    var d=document.getElementById(b.dataset.open); if(!d) return;
    var form=d.querySelector('form'), thanks=d.querySelector('.interest-thanks'), err=d.querySelector('.form-error');
    var L=JSON.parse(form.dataset.i18n||'{}'), sendBtn=form.querySelector('[type=submit]'), sendLabel=sendBtn.textContent;
    function close(){ if(d.open) d.close(); }
    d.addEventListener('close',function(){document.body.classList.remove('dlg-open');});
    b.addEventListener('click',function(){
      form.hidden=false; thanks.hidden=true; err.hidden=true;
      if(d.showModal) d.showModal(); else d.setAttribute('open','');
      document.body.classList.add('dlg-open');
      var n=form.querySelector('[name=name]'); if(n) n.focus();
    });
    d.querySelectorAll('[data-close]').forEach(function(c){c.addEventListener('click',close);});
    d.addEventListener('click',function(e){if(e.target===d) close();});
    function done(){ form.hidden=true; thanks.hidden=false; form.reset(); }
    function fail(){ err.textContent=L.form_error; err.hidden=false; sendBtn.disabled=false; sendBtn.textContent=sendLabel; }
    form.addEventListener('submit',function(e){
      e.preventDefault(); err.hidden=true;
      if(!form.checkValidity()){ form.reportValidity(); return; }
      var f=new FormData(form), ep=form.dataset.endpoint;
      if(!ep){ // no backend yet: send the same request through WhatsApp
        var txt=f.get('message')+(f.get('offer')?' '+L.msg_offer.replace('{offer}',f.get('offer')):'')
          +(f.get('comment')?' '+f.get('comment'):'')+' '+f.get('url')+' '
          +L.msg_from.replace('{name}',f.get('name')).replace('{email}',f.get('email'));
        window.open('https://wa.me/'+form.dataset.wa+'?text='+encodeURIComponent(txt),'_blank','noopener');
        done(); return;
      }
      sendBtn.disabled=true; sendBtn.textContent=L.form_sending;
      // Google Apps Script web app: a simple form POST (no preflight). Show thanks only when the
      // script answers {"ok":true}, i.e. the request is recorded in the Sheet.
      fetch(ep,{method:'POST',body:new URLSearchParams(f)})
        .then(function(r){ return r.json(); })
        .then(function(j){ if(!j || !j.ok) throw new Error((j && j.error) || 'not ok');
          sendBtn.disabled=false; sendBtn.textContent=sendLabel; done(); })
        .catch(fail);
    });
  });

  // Gallery lightbox
  var g=document.querySelector('.gallery'); if(!g) return;
  var links=[].slice.call(g.querySelectorAll('a[data-index]')); if(!links.length) return;
  var lb=document.createElement('div'); lb.className='lb'; lb.setAttribute('role','dialog'); lb.setAttribute('aria-modal','true');
  lb.innerHTML='<img alt=""><p class="lb-cap"></p><button class="lb-close" type="button">×</button><button class="lb-prev" type="button">‹</button><button class="lb-next" type="button">›</button>';
  document.body.appendChild(lb);
  var img=lb.querySelector('img'), cap=lb.querySelector('.lb-cap'), i=0;
  lb.querySelector('.lb-close').setAttribute('aria-label',g.dataset.labelClose);
  lb.querySelector('.lb-prev').setAttribute('aria-label',g.dataset.labelPrev);
  lb.querySelector('.lb-next').setAttribute('aria-label',g.dataset.labelNext);
  function show(n){
    i=(n+links.length)%links.length; var a=links[i];
    img.src=a.getAttribute('href'); img.alt=a.dataset.caption;
    cap.textContent=a.dataset.caption+' · '+g.dataset.labelOf.replace('{n}',i+1).replace('{total}',links.length);
  }
  function open(n){show(n); lb.classList.add('open'); document.body.classList.add('lb-open');}
  function close(){lb.classList.remove('open'); document.body.classList.remove('lb-open');}
  links.forEach(function(a,n){a.addEventListener('click',function(e){e.preventDefault(); open(n);});});
  lb.querySelector('.lb-close').addEventListener('click',close);
  lb.querySelector('.lb-prev').addEventListener('click',function(){show(i-1);});
  lb.querySelector('.lb-next').addEventListener('click',function(){show(i+1);});
  lb.addEventListener('click',function(e){if(e.target===lb) close();});
  document.addEventListener('keydown',function(e){
    if(!lb.classList.contains('open')) return;
    if(e.key==='Escape') close(); else if(e.key==='ArrowLeft') show(i-1); else if(e.key==='ArrowRight') show(i+1);
  });
  var x0=null;
  lb.addEventListener('touchstart',function(e){x0=e.touches[0].clientX;},{passive:true});
  lb.addEventListener('touchend',function(e){if(x0===null) return; var dx=e.changedTouches[0].clientX-x0; if(Math.abs(dx)>40) show(i+(dx<0?1:-1)); x0=null;});
})();
