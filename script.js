document.addEventListener("DOMContentLoaded", () => {
    const hamburger = document.getElementById('hamburger');
    const navLinks = document.getElementById('navLinks');
    const themeToggle = document.getElementById('themeToggle');

    const applyTheme = (theme) => {
        const isLight = theme === 'light';
        document.body.classList.toggle('light-mode', isLight);
        document.documentElement.style.colorScheme = isLight ? 'light' : 'dark';
        localStorage.setItem('nutritech-theme', theme);

        if (themeToggle) {
            themeToggle.textContent = isLight ? '☀️' : '🌙';
            themeToggle.setAttribute('aria-label', isLight ? 'Ativar modo escuro' : 'Ativar modo claro');
        }
    };

    const savedTheme = localStorage.getItem('nutritech-theme') || 'dark';
    applyTheme(savedTheme);

    if(themeToggle) {
        themeToggle.addEventListener('click', () => {
            const nextTheme = document.body.classList.contains('light-mode') ? 'dark' : 'light';
            applyTheme(nextTheme);
        });
    }

    if(hamburger) {
        hamburger.addEventListener('click', () => {
            navLinks.classList.toggle('active');
        });
    }

    const locationBtn = document.getElementById('locationBtn');
    if(locationBtn) {
        locationBtn.addEventListener('click', () => {
            if (navigator.geolocation) {
                locationBtn.innerHTML = 'Buscando...';
                navigator.geolocation.getCurrentPosition(
                    async (position) => {
                        try {
                            const lat = position.coords.latitude;
                            const lon = position.coords.longitude;
                            const response = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}`);
                            const data = await response.json();
                            const city = data.address.city || data.address.town || data.address.village || 'Sua Região';
                            locationBtn.innerHTML = city;
                        } catch (error) {
                            locationBtn.innerHTML = 'Indisponível';
                        }
                    },
                    () => {
                        locationBtn.innerHTML = 'Negado';
                    }
                );
            } else {
                locationBtn.innerHTML = 'Não suportado';
            }
        });
    }

    const contactForm = document.getElementById('contactForm');
    if(contactForm) {
        const statusEl = document.getElementById('contactStatus');

        contactForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const nomeInput = contactForm.querySelector('[name="nome"], #contactName') || contactForm.querySelectorAll('input')[0];
            const emailInput = contactForm.querySelector('[name="email"], #contactEmail') || contactForm.querySelectorAll('input')[1];
            const msgInput = contactForm.querySelector('[name="mensagem"], #contactMessage') || contactForm.querySelector('textarea');
            const submitBtn = contactForm.querySelector('button[type="submit"]');

            const nome = (nomeInput?.value || '').trim();
            const email = (emailInput?.value || '').trim();
            const mensagem = (msgInput?.value || '').trim();

            if (!nome || !email || !mensagem) {
                if (statusEl) statusEl.textContent = 'Preencha nome, e-mail e mensagem.';
                return;
            }

            if (submitBtn) submitBtn.disabled = true;
            if (statusEl) statusEl.textContent = 'Enviando para o banco...';

            try {
                const resp = await fetch('/api/respostas', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ nome, email, mensagem }),
                });

                const data = await resp.json().catch(() => ({}));

                if (!resp.ok || !data.sucesso) {
                    throw new Error(data.erro || 'Erro ao salvar resposta.');
                }

                if (statusEl) {
                    statusEl.textContent = 'Enviado! Dados salvos na tabela respostas_formulario.';
                }
                alert('Mensagem enviada com sucesso!');
                contactForm.reset();
            } catch (err) {
                console.error('Erro ao enviar formulário:', err);
                if (statusEl) {
                    statusEl.textContent = 'Erro ao enviar: ' + (err.message || 'tente novamente.');
                }
                alert('Não foi possível enviar agora. Tente novamente.');
            } finally {
                if (submitBtn) submitBtn.disabled = false;
            }
        });
    }
});document.addEventListener("DOMContentLoaded", () => {
    const hamburger = document.getElementById('hamburger');
    const navLinks = document.getElementById('navLinks');
    const themeToggle = document.getElementById('themeToggle');

    const applyTheme = (theme) => {
        const isLight = theme === 'light';
        document.body.classList.toggle('light-mode', isLight);
        document.documentElement.style.colorScheme = isLight ? 'light' : 'dark';
        localStorage.setItem('nutritech-theme', theme);

        if (themeToggle) {
            themeToggle.textContent = isLight ? '☀️' : '🌙';
            themeToggle.setAttribute('aria-label', isLight ? 'Ativar modo escuro' : 'Ativar modo claro');
        }
    };

    const savedTheme = localStorage.getItem('nutritech-theme') || 'dark';
    applyTheme(savedTheme);

    if(themeToggle) {
        themeToggle.addEventListener('click', () => {
            const nextTheme = document.body.classList.contains('light-mode') ? 'dark' : 'light';
            applyTheme(nextTheme);
        });
    }

    if(hamburger) {
        hamburger.addEventListener('click', () => {
            navLinks.classList.toggle('active');
        });
    }

    const locationBtn = document.getElementById('locationBtn');
    if(locationBtn) {
        locationBtn.addEventListener('click', () => {
            if (navigator.geolocation) {
                locationBtn.innerHTML = 'Buscando...';
                navigator.geolocation.getCurrentPosition(
                    async (position) => {
                        try {
                            const lat = position.coords.latitude;
                            const lon = position.coords.longitude;
                            const response = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}`);
                            const data = await response.json();
                            const city = data.address.city || data.address.town || data.address.village || 'Sua Região';
                            locationBtn.innerHTML = city;
                        } catch (error) {
                            locationBtn.innerHTML = 'Indisponível';
                        }
                    },
                    () => {
                        locationBtn.innerHTML = 'Negado';
                    }
                );
            } else {
                locationBtn.innerHTML = 'Não suportado';
            }
        });
    }

    const contactForm = document.getElementById('contactForm');
    if(contactForm) {
        contactForm.addEventListener('submit', (e) => {
            e.preventDefault();
            alert('Mensagem enviada com sucesso!');
            contactForm.reset();
        });
    }
});
