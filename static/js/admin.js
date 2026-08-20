(function () {
  "use strict";

  const el = (id) => document.getElementById(id);
  const idleBlock = el("idleBlock");
  const activeBlock = el("activeBlock");
  const finishedBlock = el("finishedBlock");
  const connStatus = el("connStatus");
  const employeeCountEl = el("employeeCount");
  const timerCircle = el("timerCircle");
  const scoreboardEl = el("scoreboard");
  const groupStatusBody = el("groupStatusBody");
  const pauseBtn = el("pauseBtn");
  const resumeBtn = el("resumeBtn");
  const nextBtn = el("nextBtn");
  const finishBtn = el("finishBtn");

  let ws = null;
  let reconnectDelay = 1000;
  let lastScoreboard = [];

  function wsUrl() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${location.host}/ws/admin`;
  }

  function connect() {
    ws = new WebSocket(wsUrl());

    ws.onopen = () => {
      connStatus.textContent = "Ulandi";
      connStatus.style.color = "var(--green)";
      reconnectDelay = 1000;
    };

    ws.onclose = () => {
      connStatus.textContent = "Uzildi, qayta ulanmoqda...";
      connStatus.style.color = "var(--red)";
      setTimeout(connect, reconnectDelay);
      reconnectDelay = Math.min(reconnectDelay * 1.6, 10000);
    };

    ws.onerror = () => {
      try { ws.close(); } catch (e) { /* jim */ }
    };

    ws.onmessage = (evt) => {
      let msg;
      try { msg = JSON.parse(evt.data); } catch (e) { return; }
      handleMessage(msg);
    };
  }

  function send(cmd) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: cmd }));
    }
  }

  function showBlock(name) {
    idleBlock.style.display = name === "idle" ? "" : "none";
    activeBlock.style.display = name === "active" ? "" : "none";
    finishedBlock.style.display = name === "finished" ? "" : "none";
  }

  function handleMessage(msg) {
    switch (msg.type) {
      case "state":
        renderState(msg);
        break;
      case "question":
        renderQuestion(msg);
        break;
      case "tick":
        renderTick(msg.time_left);
        break;
      case "question_result":
        el("gameStatus").textContent = "Savol yakunlandi, keyingisiga o'tilmoqda...";
        break;
      case "paused":
        pauseBtn.style.display = "none";
        resumeBtn.style.display = "";
        el("gameStatus").textContent = "PAUZADA";
        break;
      case "resumed":
        pauseBtn.style.display = "";
        resumeBtn.style.display = "none";
        el("gameStatus").textContent = "FAOL";
        renderTick(msg.time_left);
        break;
      case "game_finished":
        renderFinished(msg);
        break;
      case "employee_count":
        employeeCountEl.textContent = `${msg.count} xodim ulangan`;
        break;
      case "error":
        alert(msg.message);
        break;
      default:
        break;
    }
    if (msg.scoreboard) {
      lastScoreboard = msg.scoreboard;
      renderScoreboard(msg.scoreboard);
      renderGroupStatus();
    }
  }

  function renderState(msg) {
    if (msg.status === "IDLE") {
      showBlock("idle");
    } else if (msg.status === "GAME_FINISHED") {
      renderFinished(msg);
    } else if (msg.question) {
      showBlock("active");
      el("qIndex").textContent = msg.index;
      el("qTotal").textContent = msg.total;
      el("qText").textContent = msg.question.text;
      el("gameStatus").textContent = msg.status === "PAUSED" ? "PAUZADA" : "FAOL";
      pauseBtn.style.display = msg.status === "PAUSED" ? "none" : "";
      resumeBtn.style.display = msg.status === "PAUSED" ? "" : "none";
      if (typeof msg.time_left === "number") renderTick(msg.time_left);
    } else {
      showBlock("idle");
    }
  }

  function renderQuestion(msg) {
    showBlock("active");
    el("qIndex").textContent = msg.index;
    el("qTotal").textContent = msg.total;
    el("qText").textContent = msg.question.text;
    el("gameStatus").textContent = "FAOL";
    pauseBtn.style.display = "";
    resumeBtn.style.display = "none";
    renderTick(msg.time_left);
  }

  function renderTick(timeLeft) {
    timerCircle.textContent = timeLeft;
    timerCircle.classList.remove("warn", "danger");
    if (timeLeft <= 3) timerCircle.classList.add("danger");
    else if (timeLeft <= 7) timerCircle.classList.add("warn");
  }

  function renderScoreboard(list) {
    scoreboardEl.innerHTML = "";
    let rank = 1;
    list.forEach((g) => {
      const li = document.createElement("li");
      if (rank === 1 && g.points > 0) li.classList.add("leader");
      li.innerHTML = `
        <span class="rank">${rank}</span>
        <span class="name"><span class="dot" style="background:${g.color}"></span>${g.name}</span>
        <span class="points">${g.points}</span>
      `;
      scoreboardEl.appendChild(li);
      rank++;
    });
  }

  function renderGroupStatus() {
    if (!groupStatusBody) return;
    groupStatusBody.innerHTML = "";
    lastScoreboard.forEach((g) => {
      const tr = document.createElement("tr");
      const statusText = g.locked
        ? '<span class="locked-tag">LOCKED</span>'
        : '<span class="small-muted">ACTIVE</span>';
      tr.innerHTML = `
        <td><span class="dot" style="background:${g.color}"></span> ${g.name}</td>
        <td>${statusText}</td>
      `;
      groupStatusBody.appendChild(tr);
    });
  }

  function renderFinished(msg) {
    showBlock("finished");
    const board = msg.scoreboard || [];
    if (board.length) {
      el("finalWinnerName").textContent = board[0].name;
    }
  }

  pauseBtn.addEventListener("click", () => send("pause"));
  resumeBtn.addEventListener("click", () => send("resume"));
  nextBtn.addEventListener("click", () => send("next_question"));
  finishBtn.addEventListener("click", () => {
    if (confirm("O'yinni yakunlashni tasdiqlaysizmi?")) send("finish");
  });

  connect();
})();
