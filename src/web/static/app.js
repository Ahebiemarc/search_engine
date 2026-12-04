// Explorateur de postings : appelle /api/postings et affiche le résultat (textContent => pas d'injection HTML)
document.getElementById("lookup").addEventListener("submit", async (e) => {
  e.preventDefault();
  const box = document.getElementById("postings");
  const word = document.getElementById("term").value.trim();
  box.replaceChildren();
  if (!word) return;
  const data = await (await fetch("/api/postings?term=" + encodeURIComponent(word))).json();
  const head = document.createElement("p");
  head.className = "muted";
  head.textContent = data.term
    ? `« ${data.input} » → terme indexé « ${data.term} » · df = ${data.df}`
    : "Mot vide ou invalide (supprimé par l’analyse).";
  box.append(head);
  for (const r of data.postings) {
    const row = document.createElement("div");
    row.className = "posting";
    const t = document.createElement("strong");
    t.textContent = r.title;
    const d = document.createElement("span");
    d.textContent = `${r.doc_id} · tf=${r.tf} · positions [${r.positions.join(", ")}]`;
    row.append(t, d);
    box.append(row);
  }
});
