 
// ================= CONFIGURAÇÃO =================
const BASE_URL = "https://docmind-nio4.onrender.com";
let TOKEN = localStorage.getItem("docmind_token") || null;
// =================================================

// Alternar entre telas
function mostrarCadastro() {
    document.getElementById("form-login").style.display = "none";
    document.getElementById("form-cadastro").style.display = "block";
}

function mostrarLogin() {
    document.getElementById("form-cadastro").style.display = "none";
    document.getElementById("form-login").style.display = "block";
}

async function fazerCadastro() {
    const nome = document.getElementById("nome-cadastro").value;
    const email = document.getElementById("email-cadastro").value;
    const senha = document.getElementById("senha-cadastro").value;

    if (!nome || !email || !senha) {
        alert("Preencha todos os campos!");
        return;
    }

    try {
        const resposta = await fetch(`${BASE_URL}/auth/registro`, {
            method: "POST",
            headers: {
// ================= CONFIGURAÇÃO =================
const BASE_URL = "https://docmind-nio4.onrender.com";
let TOKEN = localStorage.getItem("docmind_token") || null;
// =================================================

// Alternar entre telas
function mostrarCadastro() {
    document.getElementById("form-login").style.display = "none";
    document.getElementById("form-cadastro").style.display = "block";
}

function mostrarLogin() {
    document.getElementById("form-cadastro").style.display = "none";
    document.getElementById("form-login").style.display = "block";
}

async function fazerCadastro() {
    const nome = document.getElementById("nome-cadastro").value;
    const email = document.getElementById("email-cadastro").value;
    const senha = document.getElementById("senha-cadastro").value;

    if (!nome || !email || !senha) {
        alert("Preencha todos os campos!");
        return;
    }

    try {
        const resposta = await fetch(`${BASE_URL}/auth/registro`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nome, email, senha })
        });

        if (resposta.ok) {
            alert("Conta criada! Faça login agora ✅");
            mostrarLogin();
        } else {
            const erro = await resposta.json();
            alert("Erro: " + (erro.detail || "Não foi possível criar conta"));
        }
    } catch (erro) {
        alert("Erro de conexão: verifique se o BACKEND está rodando!");
    }
}

async function fazerLogin() {
    const email = document.getElementById("email-login").value;
    const senha = document.getElementById("senha-login").value;

    if (!email || !senha) {
        alert("Preencha e-mail e senha!");
        return;
    }

    try {
        const formData = new URLSearchParams();
        formData.append("username", email);
        formData.append("password", senha);

        const resposta = await fetch(`${BASE_URL}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: formData
        });

        if (resposta.ok) {
            const dados = await resposta.json();
            TOKEN = dados.access_token;
            localStorage.setItem("docmind_token", TOKEN);
            mostrarTelaPrincipal();
        } else {
            alert("E-mail ou senha incorretos ❌");
        }
    } catch (erro) {
        alert("Erro de conexão: verifique se o BACKEND está rodando!");
    }
}

function sair() {
    localStorage.removeItem("docmind_token");
    TOKEN = null;
    mostrarTelaLogin();
}

function mostrarTelaLogin() {
    document.getElementById("tela-login").style.display = "flex";
    document.getElementById("tela-principal").style.display = "none";
}

function mostrarTelaPrincipal() {
    document.getElementById("tela-login").style.display = "none";
    document.getElementById("tela-principal").style.display = "flex";
    mostrarPagina("inicio");
    carregarDocumentos();
}

function mostrarPagina(nome) {
    // Esconder todas as páginas
    document.querySelectorAll(".pagina").forEach(p => p.style.display = "none");
    // Desmarcar todos os menus
    document.querySelectorAll(".item-menu").forEach(m => m.classList.remove("ativo"));
    
    // Mostrar página selecionada
    document.getElementById(`pagina-${nome}`).style.display = "block";
    
    // Marcar menu ativo
    event.target.closest(".item-menu")?.classList.add("ativo");

    // Atualizar título
    const titulos = {
        inicio: "Bem-vindo! 👋",
        documentos: "Meus Documentos 📄",
        chat: "Conversar com IA 💬"
    };
    document.getElementById("titulo-pagina").textContent = titulos[nome];
}

async function carregarDocumentos() {
    try {
        const resposta = await fetch(`${BASE_URL}/documentos/`, {
            headers: { "Authorization": `Bearer ${TOKEN}` }
        });

        const lista = document.getElementById("lista-documentos");
        
        if (!resposta.ok) {
            lista.innerHTML = '<p class="vazio">Não foi possível carregar os documentos.</p>';
            return;
        }

        const docs = await resposta.json();
        
        if (docs.length === 0) {
            lista.innerHTML = '<p class="vazio">Nenhum documento enviado ainda.</p>';
            return;
        }

        lista.innerHTML = docs.map(doc => `
            <div class="item-documento">
                <i class="fas fa-file-pdf"></i>
                <div>
                    <strong>${doc.titulo}</strong>
                    <small>Enviado em ${new Date(doc.data_upload).toLocaleDateString('pt-BR')}</small>
                </div>
            </div>
        `).join("");
    } catch (erro) {
        console.error("Erro ao carregar documentos:", erro);
    }
}

async function enviarPDF() {
    const titulo = document.getElementById("titulo-pdf").value;
    const arquivo = document.getElementById("arquivo-pdf").files[0];

    if (!titulo || !arquivo) {
        alert("Dê um título e selecione um arquivo PDF!");
        return;
    }

    if (arquivo.type !== "application/pdf") {
        alert("Selecione um arquivo no formato PDF!");
        return;
    }

    const formData = new FormData();
    formData.append("titulo", titulo);
    formData.append("arquivo", arquivo);

    try {
        const resposta = await fetch(`${BASE_URL}/documentos/upload`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${TOKEN}` },
            body: formData
        });

        if (resposta.ok) {
            alert("✅ PDF enviado com sucesso!");
            document.getElementById("titulo-pdf").value = "";
            document.getElementById("arquivo-pdf").value = "";
            carregarDocumentos();
        } else {
            alert("Erro ao enviar arquivo ❌");
        }
    } catch (erro) {
        alert("Erro de conexão: verifique se o BACKEND está rodando!");
    }
}

async function perguntarIA() {
    const input = document.getElementById("pergunta");
    const pergunta = input.value.trim();
    
    if (!pergunta) return;

    // Adiciona mensagem do usuário
    adicionarMensagem(pergunta, "usuario");
    input.value = "";

    // Mostra "digitando..."
    const idTemp = "temp-" + Date.now();
    adicionarMensagem("Pensando... 🤔", "ia", idTemp);

    try {
        const resposta = await fetch(`${BASE_URL}/chat/perguntar`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${TOKEN}`
            },
            body: JSON.stringify({ pergunta })
        });

        // Remove "digitando..."
        const tempMsg = document.getElementById(idTemp);
        if (tempMsg) tempMsg.remove();

        if (resposta.ok) {
            const dados = await resposta.json();
            let textoResposta = dados.resposta;
            if (dados.fontes && dados.fontes.length > 0) {
                textoResposta += "\n\n📌 Fontes: " + dados.fontes.join(", ");
            }
            adicionarMensagem(textoResposta, "ia");
        } else {
            adicionarMensagem("Desculpe, houve um erro ao processar sua pergunta.", "ia");
        }
    } catch (erro) {
        const tempMsg = document.getElementById(idTemp);
        if (tempMsg) tempMsg.remove();
        adicionarMensagem("Erro de conexão — verifique se o BACKEND está rodando.", "ia");
    }
}

function adicionarMensagem(texto, tipo, id = null) {
    const historico = document.getElementById("historico-chat");
    const div = document.createElement("div");
    div.className = `mensagem ${tipo}`;
    if (id) div.id = id;
    
    div.innerHTML = `
        <i class="fas fa-${tipo === 'usuario' ? 'user' : 'robot'}"></i>
        <div class="texto">${texto.replace(/\n/g, '<br>')}</div>
    `;
    
    historico.appendChild(div);
    historico.scrollTop = historico.scrollHeight;
}

// Verificar se já está logado ao carregar a página
window.onload = function() {
    if (TOKEN) {
        mostrarTelaPrincipal();
    } else {
        mostrarTelaLogin();
    }
    
    // Permitir enviar pergunta com Enter
    document.getElementById("pergunta").addEventListener("keypress", function(e) {
        if (e.key === "Enter") perguntarIA();
    });
};

