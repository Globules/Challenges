(function () {
  const COLS = 20, ROWS = 20, CELL = 20;
  const canvas = document.getElementById("gameCanvas");
  const ctx    = canvas.getContext("2d");
  const scoreEl   = document.getElementById("scoreDisplay");
  const hiEl      = document.getElementById("hiDisplay");
  const submitBtn = document.getElementById("submitBtn");
  const msgEl     = document.getElementById("gameMsg");
  const overlay   = document.getElementById("overlay");

  let snake, dir, nextDir, food, score, hiScore, running, paused, loop;
  hiScore = 0;

  function init() {
    snake   = [{x:10,y:10},{x:9,y:10},{x:8,y:10}];
    dir     = {x:1,y:0};
    nextDir = {x:1,y:0};
    score   = 0;
    running = true;
    paused  = false;
    placeFood();
    updateScoreUI();
    submitBtn.disabled = true;
    msgEl.textContent  = "";
    overlay.style.display = "none";
    clearInterval(loop);
    loop = setInterval(tick, 110);
  }

  function placeFood() {
    let pos;
    do {
      pos = {x: Math.floor(Math.random()*COLS), y: Math.floor(Math.random()*ROWS)};
    } while (snake.some(s => s.x===pos.x && s.y===pos.y));
    food = pos;
  }

  function tick() {
    if (!running || paused) return;
    dir = nextDir;
    const head = {x: snake[0].x + dir.x, y: snake[0].y + dir.y};
    if (head.x < 0 || head.x >= COLS || head.y < 0 || head.y >= ROWS) return gameOver();
    if (snake.some(s => s.x===head.x && s.y===head.y)) return gameOver();
    snake.unshift(head);
    if (head.x === food.x && head.y === food.y) {
      score += 10;
      if (score > hiScore) hiScore = score;
      updateScoreUI();
      placeFood();
    } else {
      snake.pop();
    }
    draw();
  }

  function gameOver() {
    running = false;
    clearInterval(loop);
    submitBtn.disabled = false;
    draw();
    overlay.innerHTML =
      "<h2>Game Over</h2>" +
      "<p>Score: <strong style='color:var(--accent)'>" + score + "</strong></p>" +
      "<p style='font-size:0.8rem;color:var(--text-muted)'>Press <strong>R</strong> to restart, or submit your score below.</p>" +
      "<button class='primary-btn' onclick='startGame()'>Restart</button>";
    overlay.style.display = "flex";
  }

  function draw() {
    ctx.fillStyle = "#0a0a0d";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "rgba(255,255,255,0.04)";
    for (let x = 0; x < COLS; x++)
      for (let y = 0; y < ROWS; y++)
        ctx.fillRect(x*CELL + CELL/2 - 1, y*CELL + CELL/2 - 1, 2, 2);
    ctx.fillStyle = "#ef4444";
    ctx.beginPath();
    ctx.arc(food.x*CELL + CELL/2, food.y*CELL + CELL/2, CELL/2 - 2, 0, Math.PI*2);
    ctx.fill();
    snake.forEach((seg, i) => {
      const ratio = 1 - (i / snake.length) * 0.6;
      ctx.fillStyle = i === 0 ? "#e8a020" : `rgba(58,106,42,${ratio})`;
      const pad = i === 0 ? 1 : 2;
      ctx.beginPath();
      ctx.roundRect(seg.x*CELL+pad, seg.y*CELL+pad, CELL-pad*2, CELL-pad*2, i===0?4:3);
      ctx.fill();
    });
  }

  function updateScoreUI() {
    scoreEl.textContent = score;
    hiEl.textContent    = hiScore;
  }

  document.addEventListener("keydown", e => {
    switch (e.key) {
      case "ArrowUp":   case "w": case "W": if (dir.y !==  1) nextDir={x:0, y:-1}; break;
      case "ArrowDown": case "s": case "S": if (dir.y !== -1) nextDir={x:0, y:1};  break;
      case "ArrowLeft": case "a": case "A": if (dir.x !==  1) nextDir={x:-1,y:0};  break;
      case "ArrowRight":case "d": case "D": if (dir.x !== -1) nextDir={x:1, y:0};  break;
      case " ":
        e.preventDefault();
        if (!running) { startGame(); return; }
        paused = !paused;
        break;
      case "r": case "R":
        if (!running) startGame();
        break;
    }
  });

  window.submitScore = function () {
    const username = document.getElementById("usernameInput").value.trim() || "Anonymous";
    submitBtn.disabled = true;
    msgEl.textContent  = "Submitting...";
    const form = new FormData();
    form.append("username", username);
    form.append("score", String(score));
    fetch("/submit", {method:"POST", body:form})
      .then(function(r) { return r.text(); })
      .then(function(html) { document.open(); document.write(html); document.close(); })
      .catch(function() { msgEl.textContent = "Network error."; submitBtn.disabled = false; });
  };

  window.startGame = init;

  ctx.fillStyle = "#0a0a0d";
  ctx.fillRect(0,0,canvas.width,canvas.height);
})();
