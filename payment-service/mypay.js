const MyPay = {
  open({ order, onDone }) {
    const box = document.createElement("div");
    box.style = "position:fixed;inset:0;background:rgba(0,0,0,.7);display:flex;align-items:center;justify-content:center";
    box.innerHTML = `<div style="background:white;padding:24px;border-radius:16px;width:300px;text-align:center">
      <h3>MyPay (TEST MODE)</h3><p>Order #${order.id}: Rs ${order.amount}</p>
      <select style="width:100%;padding:10px"><option value="success">Success</option><option value="failed">Failure</option><option value="delay">Slow (5 seconds)</option><option value="down">Bank down</option></select>
      <button class="pay">Pay now</button><button class="close">Close</button></div>`;
    document.body.appendChild(box);
    const card = box.firstElementChild, pay = box.querySelector(".pay");
    box.querySelector(".close").onclick = () => box.remove();
    pay.onclick = async () => {
      pay.disabled = true;
      pay.textContent = "Processing...";
      const r = await fetch(`/orders/${order.id}/simulate?outcome=${box.querySelector("select").value}`, { method: "POST" });
      if (!r.ok) { pay.textContent = "Could not pay"; return; }
      const p = await r.json();
      const icon = { success: "?", failed: "?", pending: "?" }[p.status];
      card.innerHTML = `<h1>${icon}</h1><h3>Payment ${p.status}</h3><p><a href="/receipt/${p.id}" target="_blank">View receipt</a></p><button>Done</button>`;
      card.querySelector("button").onclick = () => box.remove();
      onDone(p);
    };
  }
};

