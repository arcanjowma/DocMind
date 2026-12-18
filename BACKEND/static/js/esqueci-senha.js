const API_URL = window.location.origin;

const form = document.getElementById("formEsqueciSenha");
const mensagem = document.getElementById("mensagem");
const botao = form.querySelector("button[type='submit']");

function mostrarMensagem(texto, tipo) {
    mensagem.className = `mensagem-oculta ${tipo}`;
    mensagem.textContent = texto;
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    botao.disabled = true;
    mostrarMensagem("", "");

    try {
        const resposta = await fetch(`${API_URL}/recuperar-senha/solicitar`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email: document.getElementById("email").value })
        });
        const dados = await resposta.json();

        if (!resposta.ok) {
            const detalhe = typeof dados.detail === "string"
                ? dados.detail
                : Array.isArray(dados.detail)
                    ? "Informe um endereço de e-mail válido."
                    : "Não foi possível solicitar a recuperação da senha.";
            mostrarMensagem(detalhe, "erro");
            return;
        }

        mostrarMensagem(dados.mensagem || "Se este e-mail existir, enviaremos um link de recuperação.", "sucesso");
        form.reset();
    } catch (erro) {
        console.error("Erro ao solicitar recuperação de senha:", erro);
        mostrarMensagem("Não foi possível conectar ao servidor. Tente novamente.", "erro");
    } finally {
        botao.disabled = false;
    }
});
