"""Logo de fête sur le site et dans l'appli web (30/12/2026) : bonnet du Père Noël en décembre, toile d'araignée à
Halloween… Le calendrier (probalis/fetes.json) et les dessins (fetes_svg.json) viennent de brand/fetes.py.

Le petit script mis dans <head> regarde la date de l'appareil : pendant une fête, il met data-fete sur <html>,
remplace l'icône de l'onglet et pose le dessin de la fête sur chaque logo (svg.mark) de la page.
L'icône posée sur l'écran d'accueil d'un iPhone ne change pas : iOS la garde telle qu'au jour de l'ajout.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from markupsafe import Markup

HERE = Path(__file__).resolve().parent
CAL = HERE.parent / "fetes.json"
SVG = HERE / "fetes_svg.json"

# Le « P » sans carré (en-tête de l'appli) : repère élargi pendant une fête, pour que le dessin ne déborde pas
BARE_BOX = "14 -6 108 114"

_JS = """(function(d){var C=%(cal)s,t=new Date(),p=function(n){return(n<10?'0':'')+n},s=t.getFullYear()+'-'+p(t.getMonth()+1)+'-'+p(t.getDate()),O=%(order)s,f=null,i;for(i=0;i<C.length;i++)if(C[i][0]<=s&&s<=C[i][1]&&(f===null||O.indexOf(C[i][2])<O.indexOf(f)))f=C[i][2];if(!f)return;d.dataset.fete=f;var ic='/icons/fete/%(appli)s-'+f+'.svg';d.querySelectorAll('link[rel~="icon"]').forEach(function(l){l.parentNode.removeChild(l)});var l=document.createElement('link');l.rel='icon';l.type='image/svg+xml';l.href=ic;document.head.appendChild(l);var go=function(){fetch('/icons/fete/dessins.json').then(function(r){return r.json()}).then(function(j){var g=j.dessins[f],sh=j.reduit[f]||'';if(!g)return;var put=function(m){if(m.querySelector('.fx'))return;var bare=m.classList.contains('bare'),w=document.createElementNS('http://www.w3.org/2000/svg','g');w.setAttribute('class','fx');if(bare){m.setAttribute('viewBox','%(box)s');m.style.overflow='visible'}else{w.setAttribute('transform',sh);Array.prototype.slice.call(m.childNodes).forEach(function(c){if(!(c.classList&&c.classList.contains('mark-bg')))w.appendChild(c)})}m.appendChild(w);w.insertAdjacentHTML('beforeend',g)};document.querySelectorAll('svg.mark').forEach(put);new MutationObserver(function(){document.querySelectorAll('svg.mark:not([data-fx])').forEach(function(m){m.setAttribute('data-fx','1');put(m)})}).observe(document.body,{childList:true,subtree:true})}).catch(function(){})};if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go()})(document.documentElement)"""


def _calendar(today: date | None = None) -> list[list[str]]:
    """Les fêtes encore à venir (sur trois ans), en tableaux courts [du, au, fête]."""
    today = today or date.today()
    start = (today - timedelta(days=7)).isoformat()
    end = (today + timedelta(days=3 * 366)).isoformat()
    try:
        cal = json.loads(CAL.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [[p["du"], p["au"], p["fete"]] for p in cal if p["au"] >= start and p["du"] <= end]


ORDER = ["noel", "nouvel_an", "halloween", "paques", "aid", "saint_valentin"]


def fete_script(appli: str = "probalis") -> Markup:
    js = _JS % {"cal": json.dumps(_calendar(), separators=(",", ":")), "order": json.dumps(ORDER, separators=(",", ":")),
                "appli": "office" if appli == "office" else "probalis", "box": BARE_BOX}
    return Markup("<script>/* Logo de fête (probalis/site/fete.py) */" + js + "</script>")


def dessins() -> dict:
    return json.loads(SVG.read_text(encoding="utf-8"))
