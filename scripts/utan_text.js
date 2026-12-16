// Rent läge: döljer all text och alla loggor på en sida, så att samma bild också finns utan dem.
// Används av scripts/rendera_bild.py.
//
//   window.utanText({ dolj: ['.ruta'], behall: ['#telefon'] })
//
// Döljs automatiskt: varje element med egen text (även <text> i svg), bilder vars filnamn innehåller logo/logga,
// element med logga/logo/text i id eller klass, och toningen #vig/.vig. Andra plattor, linjer och toningar bakom texten
// känns inte igen: ange dem i "dolj" eller märk dem data-utan-text. Text som hör till motivet (appskärm, urtavla): "behall" eller data-behall.
// Text i en <canvas> eller inbränd i ett foto kan inte döljas här.
(() => {
  const NAMN = '#text,#texter,#caps,.cap,.caption,#logo,.logo,#logga,.logga,#gklogo,#vig,.vig,[data-utan-text],[data-logga]';
  const LOGGFIL = /(logo|logga)[^/]*$/i;
  window.utanText = ({ dolj = [], behall = [] } = {}) => {
    if (!document.getElementById('utan-text-stil')) {
      const s = document.createElement('style'); s.id = 'utan-text-stil';
      s.textContent = '[data-dold-text],[data-dold-text] *{visibility:hidden!important}';
      document.head.appendChild(s);
    }
    const spara = ['[data-behall]', ...behall].join(',');
    const gom = (e) => { if (e && e !== document.body && e !== document.documentElement && !e.closest(spara)) e.setAttribute('data-dold-text', ''); };
    document.querySelectorAll([NAMN, ...dolj].join(',')).forEach(gom);
    document.querySelectorAll('img,image').forEach((i) => { if (LOGGFIL.test(i.getAttribute('src') || i.getAttribute('href') || '')) gom(i); });
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (n.nodeValue.trim() && !/^(SCRIPT|STYLE|NOSCRIPT)$/.test(n.parentElement.tagName)) gom(n.parentElement);
    }
    return document.querySelectorAll('[data-dold-text]').length;
  };
})();
