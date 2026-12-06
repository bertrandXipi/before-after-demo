(function(){var c=document.querySelector('body>div[style]');c.className='px';c.removeAttribute('style');
var t=c.querySelector('table'),rest=[].slice.call(c.querySelectorAll('p,button'));var col=document.createElement('div');t.before(col);col.appendChild(t);
var side=document.createElement('div');side.innerHTML='<div class="bar"><p>Plus que <b>17,00 €</b> pour débloquer la livraison offerte</p><div class="jauge"><i></i></div><div class="up"><div><img src="img/assiette.svg" alt=""><span>Assiette Sable<br>22 €</span><button aria-label="Ajouter">+</button></div></div></div>';
rest.forEach(function(e){side.appendChild(e)});c.appendChild(side);})();
