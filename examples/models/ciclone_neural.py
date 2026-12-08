"""Exemplo: ciclone cuja partição vem de uma pequena rede neural.

Os pesos são ilustrativos, não foram treinados. A rede prevê a FRAÇÃO de cada
classe que vai ao underflow; assim o balanço de massa fecha por construção.
"""

import numpy as np

NOME = "Ciclone neural (exemplo)"
VERSAO = "1"
SAIDAS = ["overflow", "underflow"]
PARAMETROS = {
    "agua_underflow": {"padrao": 0.2, "unidade": "-", "descricao": "Fração da água ao underflow"},
}
FAIXAS = {"percentual_solidos": (30, 65)}  # onde o modelo teria sido treinado

W1 = np.array([[2.0], [-1.0]])
B1 = np.array([[-9.0], [4.0]])
W2 = np.array([[3.0, -1.0]])
B2 = -1.0


def calcular(entradas, p):
    feed = entradas["feed"]
    x = np.log10(feed["tamanhos_um"])[None, :]
    rede = 1 / (1 + np.exp(-(W2 @ np.tanh(W1 @ x + B1) + B2)))[0]
    fracao = p["agua_underflow"] + (1 - p["agua_underflow"]) * rede
    solidos, agua = feed["solidos"], feed["agua"]
    under = solidos * fracao[:, None]
    return {
        "underflow": (under, agua * p["agua_underflow"]),
        "overflow": (solidos - under, agua * (1 - p["agua_underflow"])),
    }
