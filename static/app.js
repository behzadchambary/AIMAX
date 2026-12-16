const $ = (s) => document.querySelector(s);
const sidebar = $("#sidebar");
$("#menuButton").addEventListener("click", () => sidebar.classList.toggle("open"));

document.querySelectorAll(".nav").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((panel) => panel.classList.remove("shown"));
    button.classList.add("active");
    $("#" + button.dataset.panel).classList.add("shown");
    sidebar.classList.remove("open");
  });
});

$("#chatForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = $("#messageInput");
  const message = input.value.trim();
  if (!message) return;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = message;
  $("#messages").appendChild(bubble);
  input.value = "";
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message})
    });
    const data = await response.json();
    const reply = document.createElement("div");
    reply.className = "bubble assistant";
    reply.textContent = data.error || "درخواست دریافت شد.";
    $("#messages").appendChild(reply);
  } catch {
    const reply = document.createElement("div");
    reply.className = "bubble assistant";
    reply.textContent = "ارتباط با سرور برقرار نشد.";
    $("#messages").appendChild(reply);
  }
});
