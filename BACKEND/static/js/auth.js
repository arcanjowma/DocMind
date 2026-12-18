function getToken() {
    return localStorage.getItem("docmind_token");
}

async function requisicaoProtegida(url, opcoes = {}) {
    const token = getToken();
    if (!token) {
        window.location.href = "index.html";
        return null;
    }

    const resposta = await fetch(url, {
        ...opcoes,
        headers: {
            ...opcoes.headers,
            "Authorization": `Bearer ${token}`
        }
    });

    if (resposta.status === 401) {
        localStorage.removeItem("docmind_token");
        window.location.href = "index.html";
        return null;
    }

    return resposta;
}
