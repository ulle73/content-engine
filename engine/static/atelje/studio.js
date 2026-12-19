"use strict";
for (const el of document.querySelectorAll("[data-media]")) {
  const player = document.getElementById(el.dataset.media);
  el.onchange = () => {
    URL.revokeObjectURL(player.src);
    player.hidden = !el.files.length;
    if (!player.hidden) player.src = URL.createObjectURL(el.files[0]);
  };
}
for (const btn of document.querySelectorAll("[data-mark]")) {
  btn.onclick = () => {
    const player = document.getElementById(btn.dataset.mark);
    player.pause();
    btn.form.elements[btn.dataset.input].value = player.currentTime.toFixed(3);
  };
}
for (const el of document.querySelectorAll("[data-filter]")) {
  const select = el.form.elements.club;
  el.oninput = () => {
    const query = el.value.toLocaleLowerCase("sv");
    for (const opt of select.options) {
      opt.hidden = !opt.text.toLocaleLowerCase("sv").includes(query);
      if (opt.hidden && !select.multiple) opt.selected = false;
    }
    if (!select.multiple) select.selectedIndex = [...select.options].findIndex(x => !x.hidden);
  };
}
for (const form of document.querySelectorAll("form[data-submit]")) {
  form.onsubmit = () => { form.querySelector("button:not([type=button])").disabled = true; };
}
for (const el of document.querySelectorAll("[data-swipe]")) {
  const details = el.closest("details");
  const session = crypto.randomUUID();
  let last = 0;
  let delay;
  function record() {
    if (!details.open || !el.clientWidth) return;
    const card = 1 + Math.round(el.scrollLeft/el.clientWidth);
    if (card <= last) return;
    last = card;
    fetch(el.dataset.swipe,{method:"POST",body:new URLSearchParams({
      session,card,csrfmiddlewaretoken:document.querySelector("[name=csrfmiddlewaretoken]").value
    }),keepalive:true});
  }
  details.ontoggle = record;
  el.onscroll = () => {clearTimeout(delay);delay=setTimeout(record,180);};
  for (const button of details.querySelectorAll("[data-turn]")) {
    button.onclick = () => el.scrollBy({left:el.clientWidth*Number(button.dataset.turn),behavior:"smooth"});
  }
}
const canvas = document.querySelector("[data-mask]");
if (canvas) {
  const ctx=canvas.getContext("2d"), image=new Image(), points=[];
  function draw() {
    ctx.drawImage(image,0,0);
    ctx.beginPath();
    for (const [x,y] of points) ctx.lineTo(x*canvas.width,y*canvas.height);
    ctx.closePath();
    ctx.lineWidth=6;
    ctx.strokeStyle="#ffdc72";
    ctx.stroke();
    ctx.fillStyle="#46ffac40";
    ctx.fill();
    canvas.closest("form").elements.polygon.value=JSON.stringify(points);
  }
  image.onload=draw;
  image.src=canvas.dataset.mask;
  canvas.onclick=e=>{points.push([e.offsetX/canvas.clientWidth,e.offsetY/canvas.clientHeight]);draw();};
  document.querySelector("[data-undo]").onclick=()=>{points.pop();draw();};
}
