const API_URL = window.location.origin;

const form = document.getElementById("formRedefinir");
const campoToken = document.getElementById("token");
const campoSenha = document.getElementById("nova_senha");
const campoConfirmacao = document.getElementById("confirmar_senha");
const botao = document.getElementById("btnSalvar");
const mensagem = document.getElementById("mensagem");

function mostrarMensagem(texto, tipo) {
    mensagem.className = `mensagem-oculta ${tipo}`;
    mensagem.textContent = texto;
}

function ocultarFormulario() {
    form.style.display = "none";
}

async function validarToken() {
    const token = new URLSearchParams(window.location.search).get("token");
    if (!token) {
        mostrarMensagem("Token inválido ou ausente. Verifique o link enviado ao seu e-mail.", "erro");
        ocultarFormulario();
        return;
    }

    campoToken.value = token;

    try {
        const resposta = await fetch(`${API_URL}/recuperar-senha/verificar/${encodeURIComponent(token)}`);
        const dados = await resposta.json();

        if (!resposta.ok || !dados.valido) {
            mostrarMensagem(dados.detail || "Este link é inválido ou expirou. Solicite uma nova recuperação.", "erro");
            ocultarFormulario();
            return;
        }

        botao.disabled = false;
    } catch (erro) {
        console.error("Erro ao verificar token de recuperação:", erro);
        mostrarMensagem("Não foi possível validar o link. Verifique sua conexão e atualize a página.", "erro");
        ocultarFormulario();
    }
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (campoSenha.value !== campoConfirmacao.value) {
        mostrarMensagem("As senhas informadas não coincidem.", "erro");
        campoConfirmacao.focus();
        return;
    }

    botao.disabled = true;
    let senhaRedefinida = false;

    try {
        const resposta = await fetch(`${API_URL}/recuperar-senha/confirmar`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                token: campoToken.value,
                nova_senha: campoSenha.value
            })
        });
        const dados = await resposta.json();

        if (!resposta.ok) {
            mostrarMensagem(dados.detail || "Não foi possível redefinir a senha.", "erro");
            return;
        }

        senhaRedefinida = true;
        mostrarMensagem("✅ Senha redefinida com sucesso! Redirecionando...", "sucesso");
        window.setTimeout(() => {
            window.location.href = "index.html";
        }, 2000);
    } catch (erro) {
        console.error("Erro ao redefinir senha:", erro);
        mostrarMensagem("Não foi possível conectar ao servidor. Tente novamente.", "erro");
    } finally {
        if (!senhaRedefinida) {
            botao.disabled = false;
        }
    }
});

validarToken();
