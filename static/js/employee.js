(function () {
  "use strict";

  const el = (id) => document.getElementById(id);
  const idleView = el("idleView");
  const questionView = el("questionView");
  const finishedView = el("finishedView");
  const connStatus = el("connStatus");
  const statusLine = el("statusLine");
  const timerCircle = el("timerCircle");
  const scoreboardEl = el("scoreboard");
  const myPointsEl = el("myPoints");
  const confettiLayer = el("confettiLayer");

  let ws = null;
  let reconnectDelay = 1000;
  let currentQuestionId = null;
  let hasAnsweredThisQuestion = false;
  let myGroupId = window.QUIZ_USER.groupId;

  function wsUrl() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${location.host}/ws/employee`;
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
        renderQuestionResult(msg);
        break;
      case "group_wrong":
        markMyGroupWrong();
        break;
      case "answer_ack":
        handleAnswerAck(msg);
        break;
      case "paused":
        statusLine.textContent = "O'yin admin tomonidan pauza qilindi.";
        statusLine.className = "status-line info";
        break;
      case "resumed":
        statusLine.textContent = "";
        renderTick(msg.time_left);
        break;
      case "game_finished":
        renderGameFinished(msg);
        break;
      case "daily_winner":
        showBanner("🏆 BUGUNGI G'OLIB", msg.winners);
        break;
      case "weekly_winner":
        showBanner("🏆 HAFTANING G'OLIBI", msg.winners);
        break;
      default:
        break;
    }
    if (msg.scoreboard) {
      renderScoreboard(msg.scoreboard);
    }
  }

  function showView(name) {
    idleView.style.display = name === "idle" ? "" : "none";
    questionView.style.display = name === "question" ? "" : "none";
    finishedView.style.display = name === "finished" ? "" : "none";
  }

  function renderState(msg) {
    if (msg.status === "IDLE") {
      showView("idle");
    } else if (msg.status === "GAME_FINISHED") {
      renderGameFinished(msg);
    } else if (msg.question) {
      renderQuestion(msg, /*fromState=*/true);
      if (typeof msg.time_left === "number") renderTick(msg.time_left);
      if (msg.locked_groups && msg.locked_groups.includes(myGroupId)) {
        markMyGroupWrong(true);
      }
    } else {
      showView("idle");
    }
  }

  function renderQuestion(msg, fromState) {
    showView("question");
    currentQuestionId = msg.question.id;
    hasAnsweredThisQuestion = false;
    el("qIndex").textContent = msg.index;
    el("qTotal").textContent = msg.total;
    el("qText").textContent = msg.question.text;
    el("optA").textContent = msg.question.option_a;
    el("optB").textContent = msg.question.option_b;
    el("optC").textContent = msg.question.option_c;
    el("optD").textContent = msg.question.option_d;
    statusLine.textContent = "";
    statusLine.className = "status-line info";
    document.querySelectorAll(".answer-btn").forEach((b) => {
      b.disabled = false;
      b.classList.remove("chosen", "correct", "wrong");
    });
    if (!fromState) renderTick(msg.time_left);
  }

  function renderTick(timeLeft) {
    timerCircle.textContent = timeLeft;
    timerCircle.classList.remove("warn", "danger");
    if (timeLeft <= 3) timerCircle.classList.add("danger");
    else if (timeLeft <= 7) timerCircle.classList.add("warn");
  }

  function markMyGroupWrong(silent) {
    document.querySelectorAll(".answer-btn").forEach((b) => (b.disabled = true));
    if (!silent) {
      statusLine.textContent = "Jamoangiz bu savolda noto'g'ri javob berdi.";
      statusLine.className = "status-line bad";
    }
  }

  function handleAnswerAck(msg) {
    if (msg.status === "correct") {
      statusLine.textContent = `🎉 To'g'ri! +${msg.points} ball`;
      statusLine.className = "status-line ok";
      highlightChoice(true);
      launchConfetti();
    } else if (msg.status === "wrong") {
      statusLine.textContent = "Jamoangiz bu savolda noto'g'ri javob berdi.";
      statusLine.className = "status-line bad";
      highlightChoice(false);
    } else if (msg.status === "locked") {
      statusLine.textContent = "Jamoangiz bu savolga allaqachon javob berdi.";
      statusLine.className = "status-line info";
    } else if (msg.status === "not_active") {
      statusLine.textContent = "Bu savol allaqachon yakunlangan.";
      statusLine.className = "status-line info";
    } else if (msg.status === "no_group") {
      statusLine.textContent = "Avval guruhingizni tanlang.";
      statusLine.className = "status-line bad";
    }
    document.querySelectorAll(".answer-btn").forEach((b) => (b.disabled = true));
  }

  function highlightChoice(correct) {
    const chosen = document.querySelector(".answer-btn.chosen");
    if (chosen) chosen.classList.add(correct ? "correct" : "wrong");
  }

  function renderQuestionResult(msg) {
    document.querySelectorAll(".answer-btn").forEach((b) => (b.disabled = true));
    if (msg.correct_option) {
      const btn = document.querySelector(`.answer-btn[data-opt="${msg.correct_option}"]`);
      if (btn) btn.classList.add("correct");
    }
    if (!statusLine.textContent) {
      if (msg.timeout) {
        statusLine.textContent = "Vaqt tugadi. Hech kim ball olmadi.";
        statusLine.className = "status-line info";
      } else if (msg.all_wrong) {
        statusLine.textContent = "Barcha guruhlar noto'g'ri javob berdi.";
        statusLine.className = "status-line info";
      } else if (msg.winner_group_id) {
        const winner = (msg.scoreboard || []).find((g) => g.id === msg.winner_group_id);
        const name = winner ? winner.name : "Boshqa jamoa";
        statusLine.textContent = `${name} birinchi bo'lib to'g'ri javob berdi!`;
        statusLine.className = "status-line info";
      }
    }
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
      if (g.id === myGroupId) myPointsEl.textContent = g.points;
      rank++;
    });
  }

  function renderGameFinished(msg) {
    showView("finished");
    const board = msg.scoreboard || [];
    if (board.length) {
      el("finalWinnerName").textContent = board[0].name;
      el("finalWinnerPoints").textContent = `${board[0].points} BALL`;
      launchConfetti();
    }
  }

  function showBanner(title, winners) {
    if (!winners || !winners.length) return;
    const names = winners.map((w) => w.name).join(" va ");
    const points = winners[0].points;
    statusLine.textContent = `${title}: ${names} (${points} ball)`;
  }

  function launchConfetti() {
    confettiLayer.style.display = "block";
    confettiLayer.innerHTML = "";
    const colors = ["#6d5ef7", "#22c55e", "#eab308", "#ef4444", "#3b82f6"];
    const count = 40;
    for (let i = 0; i < count; i++) {
      const piece = document.createElement("div");
      piece.className = "confetti-piece";
      piece.style.left = Math.random() * 100 + "vw";
      piece.style.background = colors[i % colors.length];
      piece.style.animationDuration = (2 + Math.random() * 1.5) + "s";
      piece.style.animationDelay = (Math.random() * 0.4) + "s";
      confettiLayer.appendChild(piece);
    }
    setTimeout(() => {
      confettiLayer.style.display = "none";
      confettiLayer.innerHTML = "";
    }, 3500);
  }

  document.querySelectorAll(".answer-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (hasAnsweredThisQuestion) return;
      hasAnsweredThisQuestion = true;
      document.querySelectorAll(".answer-btn").forEach((b) => (b.disabled = true));
      btn.classList.add("chosen");
      statusLine.textContent = "Javobingiz qabul qilindi...";
      statusLine.className = "status-line info";
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "submit_answer", option: btn.dataset.opt }));
      }
    });
  });

  connect();
})();
