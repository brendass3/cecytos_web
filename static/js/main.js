const container = document.getElementById('mainContainer');
        let currentUserType = 'user';
        document.getElementById('signUp').addEventListener('click', () => container.classList.add('right-panel-active'));
        document.getElementById('signIn').addEventListener('click', () => container.classList.remove('right-panel-active'));
        document.querySelectorAll('.type-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                this.parentElement.querySelectorAll('.type-btn').forEach(b => b.classList.remove('active'));
                this.classList.add('active');
                currentUserType = this.dataset.type;
            });
        });
        document.getElementById('signupForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const response = await fetch('/register', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({username: document.getElementById('signupUsername').value, password: document.getElementById('signupPassword').value, user_type: currentUserType})
            });
            const data = await response.json();
            if (data.error) { document.getElementById('signupError').textContent = data.error; document.getElementById('signupError').style.display = 'block'; }
            else { alert('Usuario creado! Ahora haz login'); container.classList.remove('right-panel-active'); }
        });
        document.getElementById('signinForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const response = await fetch('/login', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({username: document.getElementById('signinUsername').value, password: document.getElementById('signinPassword').value, user_type: currentUserType})
            });
            const data = await response.json();
            if (data.error) { document.getElementById('signinError').textContent = data.error; document.getElementById('signinError').style.display = 'block'; }
            else { window.location.href = data.redirect; }
        });
        document.addEventListener("DOMContentLoaded", () => {});

