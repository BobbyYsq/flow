/* read before the page is first drawn: the outline the page before left for this one (opening.js), so nothing blinks white in between */
(()=>{const o=JSON.parse(sessionStorage.getItem("flow3-opening")||"null"),a=document.getElementById("app");
  if(o&&o.path===location.pathname&&!a.firstChild)a.innerHTML=o.html})();
