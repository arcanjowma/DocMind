function getToken() {
    return localStorage.getItem("docmind_token");
}

async function fetchProtected(url, options = {}) {
    const token = getToken();
    if (!token) {
        window.location.href = "index.html";
        return null;
    }

    const response = await fetch(url, {
        ...options,
        headers: {
            ...options.headers,
            "Authorization": `Bearer ${token}`
        }
    });

    if (response.status === 401) {
        localStorage.removeItem("docmind_token");
        window.location.href = "index.html";
        return null;
    }

    return response;
}
