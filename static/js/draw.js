document.addEventListener("DOMContentLoaded", () => {
  const paper = document.getElementById("paper");
  if (!paper) return;

  const textarea = paper.querySelector("textarea");
  const canvas = document.getElementById("draw-canvas");
  const ctx = canvas.getContext("2d");
  const dataField = document.getElementById("id_drawing_data");
  const removeField = document.getElementById("id_remove_drawing");

  const colorInput = document.getElementById("pen-color");
  const widthInput = document.getElementById("pen-width");
  const opacityInput = document.getElementById("pen-opacity");

  const W = 1000; // внутренняя ширина холста, высота подстраивается под текст
  canvas.width = W;

  let tool = "pen";
  let drawing = false;
  let last = null;
  let base = null;   // слой: рисунок до начала штриха
  let stroke = null; // слой: только текущий штрих
  const history = [];
    // цвет текста листа в формате #rrggbb
  function textColorHex() {
    const rgb = getComputedStyle(paper).color.match(/\d+/g).slice(0, 3);
    return "#" + rgb.map((n) => Number(n).toString(16).padStart(2, "0")).join("");
  }
  colorInput.value = textColorHex();

  // размеры

  // текстовое поле растёт вместе с текстом
  function autoGrow() {
    textarea.style.height = "auto";
    textarea.style.height = textarea.scrollHeight + "px";
  }

  // холст подгоняется под высоту листа
  function syncSize() {
    const rect = paper.getBoundingClientRect();
    if (!rect.width) return;
    const h = Math.max(1, Math.round((rect.height * W) / rect.width));
    if (h === canvas.height) return;

    const tmp = document.createElement("canvas");
    tmp.width = canvas.width;
    tmp.height = canvas.height;
    tmp.getContext("2d").drawImage(canvas, 0, 0);

    canvas.height = h; // смена размера очищает холст
    ctx.drawImage(tmp, 0, 0);
  }

  function refresh() {
    autoGrow();
    syncSize();
  }

  textarea.addEventListener("input", refresh);
  new ResizeObserver(refresh).observe(paper); // изменение ширины окна
  refresh();

  // загрузка существующего рисунка

  const existing = canvas.dataset.existing;
  if (existing) {
    const img = new Image();
    img.onload = () => {
      const h = (img.naturalHeight * W) / img.naturalWidth;
      textarea.style.minHeight = h / 10 + "cqw"; // лист не ниже рисунка
      refresh();
      ctx.drawImage(img, 0, 0, W, h);
    };
    img.src = existing;
  }

  // рисование

  function makeLayer() {
    const layer = document.createElement("canvas");
    layer.width = canvas.width;
    layer.height = canvas.height;
    return layer;
  }

  function getPos(event) {
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((event.clientX - rect.left) * canvas.width) / rect.width,
      y: ((event.clientY - rect.top) * canvas.height) / rect.height,
    };
  }

  function getWidth(event) {
    let width = Number(widthInput.value);
    if (tool === "eraser") width *= 3;
    if (event.pointerType === "pen" && tool === "pen") {
      width *= 0.3 + event.pressure * 1.4; // нажим пера
    }
    return width;
  }

  // штрих рисуется на отдельном слое полностью непрозрачным, а прозрачность применяется ко всему штриху сразу.
  function segment(from, to, event) {
    const sctx = stroke.getContext("2d");
    sctx.strokeStyle = colorInput.value;
    sctx.lineWidth = getWidth(event);
    sctx.lineCap = "round";
    sctx.lineJoin = "round";
    sctx.beginPath();
    sctx.moveTo(from.x, from.y);
    sctx.lineTo(to.x, to.y);
    sctx.stroke();
  }

  function render() {
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(base, 0, 0);

    if (tool === "eraser") {
      ctx.globalCompositeOperation = "destination-out"; // стирает до прозрачности
    } else {
      ctx.globalAlpha = Number(opacityInput.value) / 100;
    }
    ctx.drawImage(stroke, 0, 0);

    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";
  }

  function saveSnapshot() {
    history.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
    if (history.length > 30) history.shift();
  }

  function syncField() {
    dataField.value = canvas.toDataURL("image/png");
    removeField.value = "";
  }

  canvas.addEventListener("pointerdown", (event) => {
    canvas.setPointerCapture(event.pointerId);
    saveSnapshot();

    base = makeLayer();
    base.getContext("2d").drawImage(canvas, 0, 0);
    stroke = makeLayer();

    drawing = true;
    last = getPos(event);
    segment(last, last, event);
    render();
  });

  canvas.addEventListener("pointermove", (event) => {
    if (!drawing) return;
    const pos = getPos(event);
    segment(last, pos, event);
    last = pos;
    render();
  });

  function stop() {
    if (!drawing) return;
    drawing = false;
    syncField();
  }
  canvas.addEventListener("pointerup", stop);
  canvas.addEventListener("pointercancel", stop);

  // режимы и инструменты

  const modeType = document.getElementById("mode-type");
  const modeDraw = document.getElementById("mode-draw");

  function setMode(mode) {
    paper.classList.toggle("draw-mode", mode === "draw");
    modeType.className = "btn " + (mode === "type" ? "btn-primary" : "btn-outline-primary");
    modeDraw.className = "btn " + (mode === "draw" ? "btn-primary" : "btn-outline-primary");
    if (mode === "type") textarea.focus();
  }
  modeType.addEventListener("click", () => setMode("type"));
  modeDraw.addEventListener("click", () => setMode("draw"));

  const toolButtons = {
    pen: document.getElementById("tool-pen"),
    marker: document.getElementById("tool-marker"),
    eraser: document.getElementById("tool-eraser"),
  };

  function setTool(name) {
    tool = name;
    for (const [key, button] of Object.entries(toolButtons)) {
      button.className = "btn " + (key === name ? "btn-primary" : "btn-outline-secondary");
    }
    // настройки инструментов
    if (name === "pen") {
      widthInput.value = 4;
      opacityInput.value = 100;
      colorInput.value = textColorHex();
    } else if (name === "marker") {
      widthInput.value = 24;
      opacityInput.value = 35;
      colorInput.value = "#ffe100";
    }
    setMode("draw");
  }
  for (const [key, button] of Object.entries(toolButtons)) {
    button.addEventListener("click", () => setTool(key));
  }

  // отмена и очистка

  document.getElementById("undo").addEventListener("click", () => {
    if (history.length === 0) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.putImageData(history.pop(), 0, 0);
    if (history.length === 0) {
      dataField.value = ""; // возвращение к исходному состоянию
      removeField.value = "";
    } else {
      syncField();
    }
  });

  document.getElementById("clear").addEventListener("click", () => {
    saveSnapshot();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    dataField.value = "";
    removeField.value = "1"; // удаление сохранённого рисунка
  });
});
