// Draws the lights on a canvas: about 700 of them move at once, too many for elements.

const crisp = (n) => Math.round(n) + 0.5;

function drawLine(pen, alpha, points) {
  pen.globalAlpha = alpha;
  pen.lineWidth = 1;
  pen.beginPath();
  points.forEach(([x, y], index) => { pen[index ? "lineTo" : "moveTo"](x, y); });
  pen.stroke();
}

export function createPainter(canvas) {
  const pen = canvas.getContext("2d");
  const brand = getComputedStyle(document.documentElement);
  const [snow, ember, glow] = ["snow", "ember", "glow"].map((name) => brand.getPropertyValue(`--${name}`).trim());

  const line = (alpha, ...points) => {
    pen.strokeStyle = snow;
    drawLine(pen, alpha, points);
  };
  function circle(x, y, radius, alpha) {
    pen.globalAlpha = alpha;
    pen.beginPath();
    pen.arc(x, y, radius, 0, 7);
  }

  function halo(one, radius, lit) {
    if (lit < 0.04) return;
    pen.fillStyle = one.bad ? glow : snow;
    circle(one.x, one.y, radius * 3, one.seen * lit * (one.bad ? 0.24 : 0.16));
    pen.fill();
  }
  // A right answer is a dot and a wrong one a ring, so the two differ without colour too.
  function light(one, radius, phone) {
    halo(one, radius, Math.min(1, one.swell));
    if (one.bad) {
      pen.strokeStyle = ember;
      pen.lineWidth = phone ? 1.4 : 2;
      circle(one.x, one.y, radius + (phone ? 0.3 : 1.1), one.seen);
      pen.stroke();
    } else {
      pen.fillStyle = snow;
      circle(one.x, one.y, radius, one.seen * Math.min(1, 0.78 + one.swell));
      pen.fill();
    }
  }

  function lines({ width, height, order, rowTall, panels = [], ticks = [], head, named }) {
    const tops = [...order.keys()].map((index) => head + index * rowTall);
    for (const top of tops) line(0.1, [0, crisp(top)], [width, crisp(top)]);
    for (const { x } of ticks) line(0.1, [crisp(x), head], [crisp(x), height]);
    // On a phone the model's name stands over its lights, and the line leaves it room.
    for (const panel of panels) for (const top of tops) line(0.34, [crisp(panel.line), top + named], [crisp(panel.line), top + rowTall]);
  }

  return {
    fit(width, height) {
      const dense = Math.min(2, devicePixelRatio);
      [canvas.width, canvas.height] = [width * dense, height * dense];
      pen.setTransform(dense, 0, 0, dense, 0, 0);
    },
    // `across` is the picked light's upright line, `same` its question from model to model.
    paint({ lights, room, across, same }) {
      pen.clearRect(0, 0, room.width, room.height);
      lines(room);
      if (across !== null) line(0.5, [crisp(across), room.head], [crisp(across), room.height]);
      if (same) line(0.4, ...same.map((one) => [one.x, one.y]));
      const radius = (room.phone ? 3.1 : 3) * room.size;
      for (const one of lights.filter(({ seen }) => seen >= 0.01)) light(one, radius * (1 + one.swell * 0.9), room.phone);
      pen.globalAlpha = 1;
    },
  };
}
