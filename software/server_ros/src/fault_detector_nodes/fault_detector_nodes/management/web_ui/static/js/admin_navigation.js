(() => {
  'use strict';
  const nav=document.querySelector('.dash-nav, .page-nav, .admin-nav');if(!nav)return;
  const sections=['devices','printers','detection','notifications'];
  const query=new URLSearchParams(location.search).get('section');
  const selected=location.pathname==='/configuration'?(sections.includes(query)?query:'devices'):
      ['/provisioning','/wizard'].includes(location.pathname)?'devices':location.pathname==='/system'?'system':location.pathname==='/account'?'account':'dashboard';
  const links=[['dashboard','Dashboard','/dashboard'],['devices','Devices','/configuration?section=devices'],['printers','Printers','/configuration?section=printers'],
      ['detection','Detection','/configuration?section=detection'],['notifications','Notifications','/configuration?section=notifications'],['system','System','/system'],['account','Account','/account']];
  const makeLink=(label,url,key)=>{const link=document.createElement('a');link.href=url;link.textContent=label;if(nav.classList.contains('dash-nav'))link.className='nav-link';if(key===selected)link.setAttribute('aria-current','page');return link;};
  nav.replaceChildren(...links.map(([key,label,url])=>makeLink(label,url,key)));
  const logout=location.pathname==='/account'?null:makeLink('Log out','/account','logout');
  if(logout){logout.hidden=true;logout.style.display='none';nav.append(logout);logout.addEventListener('click',async e=>{
    e.preventDefault();if(logout.dataset.busy)return;logout.dataset.busy='1';try{
      const csrf=await fetch('/csrf-token',{cache:'no-store',credentials:'same-origin'});if(!csrf.ok)throw new Error('Could not obtain CSRF token.');
      const {csrf_token}=await csrf.json();const result=await fetch('/logout',{method:'POST',cache:'no-store',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf_token},body:'{}'});
      if(result.ok||result.status===401){location.replace('/login');return;}throw new Error('Logout failed; open Account to try again.');
    }catch(error){window.alert(error.message);}finally{delete logout.dataset.busy;}});}
  let polling=false;
  async function update(){if(polling||document.hidden)return;polling=true;try{
    const response=await fetch('/session',{cache:'no-store',credentials:'same-origin'});if(!response.ok)throw new Error('Session unavailable');const state=await response.json();
    if(state.setup_required){location.replace('/setup');return;}if(!state.authenticated){location.replace('/login');return;}
    if(logout){logout.hidden=state.password_enabled!==true;logout.style.display=logout.hidden?'none':'';}
  }catch{if(logout){logout.hidden=true;logout.style.display='none';}}finally{polling=false;}}
  update();document.addEventListener('visibilitychange',update);window.addEventListener('pageshow',update);setInterval(update,10000);
})();
