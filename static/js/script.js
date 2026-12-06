
document.addEventListener("DOMContentLoaded", function () {

    // Select statistics elements
    const section = document.querySelector(".home-statistics");
    const cards = document.querySelectorAll(".home-stat-card");
    const counters = document.querySelectorAll(".home-stat-card .counter");

    if (!section || cards.length === 0) return;

    // Animate counter numbers
    function animateCounter(counter) {

        const target = Number(counter.dataset.target);
        const duration = 2000;
        const startTime = performance.now();

        function updateNumber(currentTime) {

            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);

            const easedProgress = 1 - Math.pow(1 - progress, 4);
            const currentNumber = Math.floor(easedProgress * target);

            counter.textContent = currentNumber.toLocaleString("en-US");

            if (progress < 1) {
                requestAnimationFrame(updateNumber);
            } else {
                counter.textContent = target.toLocaleString("en-US");
            }
        }

        requestAnimationFrame(updateNumber);
    }

    // Detect when statistics section enters the screen
    const observer = new IntersectionObserver((entries, observer) => {

        entries.forEach(entry => {

            if (entry.isIntersecting) {

                // Show cards one after another
                cards.forEach((card, index) => {
                    setTimeout(() => {
                        card.classList.add("show");
                    }, index * 150);
                });

                // Start counting
                counters.forEach(counter => {
                    animateCounter(counter);
                });

                // Run animation only once
                observer.unobserve(entry.target);
            }
        });

    }, {
        threshold: 0.25
    });

    observer.observe(section);

});

