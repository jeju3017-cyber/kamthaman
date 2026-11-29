
let attempts = 0;
const maxAttempts = 6;

const form = document.getElementById("guess-form");
const input = document.getElementById("guess-input");
const message = document.getElementById("message");
const history = document.getElementById("history");
const button = form.querySelector("button");
// حفظ التخمينات حسب تاريخ التحدي
const challengeDate = history.dataset.challengeDate;
const storageKey = `kamthaman_attempts_${challengeDate}`;

// استرجاع التخمينات السابقة
const savedAttempts = JSON.parse(
    localStorage.getItem(storageKey) || "[]"
);

savedAttempts.forEach(item => {
    const attempt = document.createElement("div");
    attempt.className = "attempt";

    if (item.result === "higher") {
        attempt.classList.add("higher");
        attempt.textContent = `⬆️ ${item.guess} ريال — السعر أعلى`;
    } else if (item.result === "lower") {
        attempt.classList.add("lower");
        attempt.textContent = `⬇️ ${item.guess} ريال — السعر أقل`;
    } else {
        attempt.classList.add("correct");
        attempt.textContent = `✅ ${item.guess} ريال — تخمين صحيح`;
    }

    history.appendChild(attempt);
});
// استعادة عدد المحاولات
attempts = savedAttempts.length;

// تحديث مربعات المحاولات
document.querySelectorAll(".attempt-box").forEach((box, index) => {
    if (index < attempts) {
        box.classList.add("used");
    }
});

// تحديث العداد
document.getElementById("attempt-counter").textContent =
    `المحاولات المستخدمة: ${attempts} / ${maxAttempts}`;
    // التحقق من انتهاء اللعبة بعد تحديث الصفحة
const hasWon = savedAttempts.some(
    item => item.result !== "higher" && item.result !== "lower"
);

if (attempts >= maxAttempts || hasWon) {
    input.disabled = true;
    button.disabled = true;

    const correctPrice = localStorage.getItem(
        `${storageKey}_correct_price`
    );

    if (correctPrice !== null) {
        message.innerHTML = `
            <div class="correct-price">
                ${correctPrice} ريال
            </div>
            <div>
                ${hasWon ? " فزت بالتحدي!" : "انتهت المحاولات!"}
            </div>
            <div>
                ${hasWon
                    ? "أحسنت! إجابة صحيحة "
                    : "تحدٍ جديد وسعر جديد ينتظرك غدًا! "}
            </div>
        `;
    }
}
form.addEventListener("submit", async function(event) {
    event.preventDefault();

    const guess = Number(input.value);

    if (!Number.isFinite(guess) || guess <= 0 || !Number.isInteger(guess * 2)) {
    message.textContent = "أدخل سعرًا صحيحًا بنصف ريال.";
    return;
}

    button.disabled = true;
    message.textContent = "جاري التحقق...";

    try {
        const response = await fetch("/guess", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ guess: guess })
        });

        const data = await response.json();
        console.log("Server response:", data);

        if (!response.ok) {
    message.textContent = data.error;

    if (response.status === 403 || response.status === 409) {
        input.disabled = true;
        button.disabled = true;
    }

    return;
}
        

        attempts = data.attempts;

document.querySelectorAll(".attempt-box").forEach((box, index) => {
    box.classList.remove("used", "won", "lost");

    if (index < attempts) {
        box.classList.add("used");
    }
});

document.getElementById("attempt-counter").textContent =
    `المحاولات المستخدمة: ${attempts} / ${maxAttempts}`;

if (data.finished) {
    const boxes = document.querySelectorAll(".attempt-box");

    if (data.won) {
        createParticles("win");
        boxes[attempts - 1].classList.add("won");
    } else {
        boxes.forEach(box => box.classList.add("lost"));
    }
}


        let result = "";

        if (data.result === "higher") {
            result = "⬆️ السعر أعلى من تخمينك";
        } else if (data.result === "lower") {
            result = "⬇️ السعر أقل من تخمينك";
        } else {
            result = " أحسنت! خمنت السعر الصحيح!";
        }

       const attempt = document.createElement("div");
attempt.className = "attempt";

if (data.result === "higher") {
    attempt.classList.add("higher");
    attempt.textContent = `⬆️ ${guess} ريال — السعر أعلى`;
} else if (data.result === "lower") {
    attempt.classList.add("lower");
    attempt.textContent = `⬇️ ${guess} ريال — السعر أقل`;
} else {
    attempt.classList.add("correct");
    attempt.textContent = `✅ ${guess} ريال — تخمين صحيح`;
}

        history.prepend(attempt);
        savedAttempts.unshift({
    guess: guess,
    result: data.result
});

localStorage.setItem(storageKey, JSON.stringify(savedAttempts));

       if (data.won) {
    message.innerHTML = `
        <div class="correct-price">
            ${data.correct_price} ريال
        </div>
        <div> فزت بالتحدي!</div>
        <div>أحسنت! إجابة صحيحة </div>
    `;
} else if (data.finished) {
          createParticles("lose"); 
    message.innerHTML = `
        <div class="correct-price">
            ${data.correct_price} ريال
        </div>
        <div>انتهت المحاولات!</div>
        <div>تحدٍ جديد وسعر جديد ينتظرك غدًا! </div>
    `;
} else {
            message.textContent =
                `${result} | المحاولات المتبقية: ${data.remaining}`;
        }

        input.value = "";

        if (data.finished) {
    input.disabled = true;
    button.disabled = true;
localStorage.setItem(
    `${storageKey}_correct_price`,
    data.correct_price
);
  try {
    const statsResponse = await fetch("/stats");

    if (!statsResponse.ok) {
        throw new Error("Failed to load stats");
    }

    const stats = await statsResponse.json();
    showStats(stats, data.won);

} catch (error) {
    console.error("Stats error:", error);
    message.textContent += " تعذر تحميل الإحصائيات.";
}
}

    } catch (error) {
        message.textContent = "حدث خطأ في الاتصال بالخادم.";
    } finally {
        if (attempts < maxAttempts && !input.disabled) {
            button.disabled = false;
        }
    }
});

// عناصر نافذة الإحصائيات
const statsModal = document.getElementById("stats-modal");
const closeStats = document.getElementById("close-stats");

// عرض الإحصائيات
function showStats(stats, won) {
    document.getElementById("stats-games").textContent =
        stats.games_played;

    document.getElementById("stats-wins").textContent =
        stats.wins;

    document.getElementById("stats-rate").textContent =
        stats.win_rate + "%";

    document.getElementById("stats-streak").textContent =
        stats.current_streak;

    document.getElementById("stats-best").textContent =
        stats.best_streak;

    document.getElementById("stats-title").textContent =
        won ? " أحسنت! فزت بالتحدي" : "انتهى تحدي اليوم";

    document.getElementById("stats-message").textContent =
    won
        ? "نتيجة رائعة! استمر في التحدي."
        : "حظ أوفر! تحدٍ جديد وسعر جديد ينتظرك غدًا. نراك بكرة! ";

   if (won === null) {
    statsModal.classList.remove("hidden");
} else {
    setTimeout(function () {
        statsModal.classList.remove("hidden");
        }, 750);
}
} // إغلاق دالة showStats

// إغلاق النافذة
closeStats.addEventListener("click", function() {
    statsModal.classList.add("hidden");
});
const openStats = document.getElementById("open-stats");

openStats.addEventListener("click", async function() {

    // فتح النافذة فورًا
    statsModal.classList.remove("hidden");

    document.getElementById("stats-title").textContent =
        "إحصائياتك";

    document.getElementById("stats-message").textContent =
        "جارٍ تحميل إحصائياتك...";

    try {
        const response = await fetch("/stats");

        if (!response.ok) {
            throw new Error("Failed to load stats");
        }

        const stats = await response.json();

        showStats(stats, null);

        document.getElementById("stats-title").textContent =
            "إحصائياتك";

        document.getElementById("stats-message").textContent =
            "هذه إحصائيات لعبك حتى الآن.";

    } catch (error) {
        console.error("Error loading stats:", error);

        document.getElementById("stats-message").textContent =
            "تعذر تحميل الإحصائيات.";
    }
});
// الإغلاق عند الضغط خارج المربع
statsModal.addEventListener("click", function(event) {
    if (event.target === statsModal) {
        statsModal.classList.add("hidden");
    }
});
// تشغيل نافذة شرح اللعبة
const howToModal = document.getElementById("how-to-modal");
const startPlaying = document.getElementById("start-playing");
const dontShowGuide = document.getElementById("dont-show-guide");

const guideSeen = localStorage.getItem("howToGuideDisabled");

if (guideSeen !== "true") {
    howToModal.classList.remove("hidden");
}

startPlaying.addEventListener("click", function () {
    if (dontShowGuide.checked) {
        localStorage.setItem("howToGuideDisabled", "true");
    }

    howToModal.classList.add("hidden");
});
// فتح شرح اللعبة عند الضغط على الزر
const openHowTo = document.getElementById("open-how-to");

openHowTo.addEventListener("click", function () {
    howToModal.classList.remove("hidden");
});
// إشعار الخصوصية
const cookieNotice = document.getElementById("cookie-notice");
const acceptCookies = document.getElementById("accept-cookies");

const cookiesAccepted = localStorage.getItem("cookiesAccepted");

if (cookiesAccepted === "true") {
    cookieNotice.classList.add("hidden");
} else {
    cookieNotice.classList.remove("hidden");
}

acceptCookies.addEventListener("click", function () {
    localStorage.setItem("cookiesAccepted", "true");
    cookieNotice.classList.add("hidden");
});
// إنشاء تأثير الجزيئات
function createParticles(type) {
    const colors = type === "win"
        ? ["#facc15", "#22c55e", "#f97316", "#ffffff"]
        : ["#60a5fa", "#93c5fd", "#64748b", "#ffffff"];

    for (let i = 0; i < 45; i++) {
        const particle = document.createElement("div");

        particle.className = "particle";

        particle.style.backgroundColor =
            colors[Math.floor(Math.random() * colors.length)];

        const x = (Math.random() - 0.5) * 500;
        const y = (Math.random() - 0.5) * 400;

        particle.style.setProperty("--x", `${x}px`);
        particle.style.setProperty("--y", `${y}px`);

        document.body.appendChild(particle);

        setTimeout(() => {
            particle.remove();
        }, 1100);
    }
}
