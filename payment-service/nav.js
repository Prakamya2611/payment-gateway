const links = [["/","Home"],["/shop","Shop"],["/store","Store"],["/dashboard/manage","Manage"],["/checkout","Quick Pay"],["/qr","QR"],["/send","Send"],["/dashboard","Dashboard"],["/dashboard/webhooks","Webhooks"],["/guide","Guide"]];
const nav = document.createElement("nav");
nav.innerHTML = links.map(([url, name]) => `<a href="${url}" class="${location.pathname === url ? "on" : ""}">${name}</a>`).join("");
document.body.prepend(nav);
if (location.hostname !== "localhost") document.querySelectorAll('a[href="/send"]').forEach(a => a.remove());
