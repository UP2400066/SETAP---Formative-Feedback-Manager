const getElement = (id) => document.getElementById(id);

async function api(path, method = "GET", body) {
  const response = await fetch("/api" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
    credentials: "same-origin",
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || response.statusText);
  return payload;
}

function say(text) {
  getElement("message").textContent = text;
}

async function run(action) {
  try {
    await action();
  } catch (err) {
    say(err.message);
  }
}

function showFor(user) {
  const signedIn = Boolean(user);
  getElement("auth").hidden = signedIn;
  getElement("logout").hidden = !signedIn;
  getElement("coordinator").hidden = !(signedIn && user.role === "coordinator");
  getElement("assessments").hidden = !signedIn;
  getElement("who").textContent = signedIn ? `${user.username} (${user.role})` : "";
}

async function loadAssessments(user) {
  const list = getElement("assessment-list");
  list.replaceChildren();
  const items = await api("/assessments");
  if (items.length === 0) {
    const empty = document.createElement("li");
    empty.textContent = "No assessments yet.";
    list.append(empty);
  }
  for (const a of items) {
    const li = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = a.title;
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = `${a.status} | ${a.total_marks} marks | due ${a.deadline.replace("T", " ")}`;
    li.append(title, meta);
    for (const c of a.criteria) {
      const row = document.createElement("div");
      row.textContent = `${c.name}: ${c.max_mark}`;
      li.append(row);
    }
    if (user.role === "coordinator" && a.status === "draft") {
      const open = document.createElement("button");
      open.textContent = "Open for submissions";
      open.addEventListener("click", () =>
        run(async () => {
          await api(`/assessments/${a.id}/open`, "POST");
          await loadAssessments(user);
        })
      );
      li.append(open);
    }
    if (user.role === "student") {
      const url = document.createElement("input");
      url.type = "url";
      url.placeholder = "Link to your work";
      url.setAttribute("aria-label", `Link to your work for ${a.title}`);
      const submit = document.createElement("button");
      submit.textContent = "Submit";
      submit.addEventListener("click", () =>
        run(async () => {
          const s = await api(`/assessments/${a.id}/submissions`, "POST", { url: url.value });
          say(`Submitted (attempt ${s.attempt}${s.late ? ", late" : ""}).`);
        })
      );
      li.append(url, submit);
    }
    list.append(li);
  }
}

async function refresh() {
  let user = null;
  try {
    user = await api("/me");
  } catch {
    user = null;
  }
  showFor(user);
  if (user) await loadAssessments(user);
}

getElement("auth-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(async () => {
    await api("/login", "POST", {
      username: getElement("username").value,
      password: getElement("password").value,
    });
    say("");
    await refresh();
  });
});

getElement("register").addEventListener("click", () =>
  run(async () => {
    await api("/register", "POST", {
      username: getElement("username").value,
      email: getElement("email").value,
      password: getElement("password").value,
    });
    say("Account created. You can log in now.");
  })
);

getElement("logout").addEventListener("click", () =>
  run(async () => {
    await api("/logout", "POST");
    await refresh();
  })
);

getElement("assessment-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(async () => {
    const criteria = getElement("criteria")
      .value.split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const cut = line.lastIndexOf(",");
        return { name: line.slice(0, cut).trim(), max_mark: Number(line.slice(cut + 1)) };
      });
    await api("/assessments", "POST", {
      title: getElement("title").value,
      description: getElement("description").value,
      deadline: new Date(getElement("deadline").value).toISOString(),
      criteria,
    });
    say("Assessment created as a draft.");
    event.target.reset();
    await refresh();
  });
});

refresh();
