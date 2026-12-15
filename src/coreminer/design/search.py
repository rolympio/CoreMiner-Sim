"""Métodos de busca global alternativos à differential_evolution (que fica em optimize).

Explicação para engenheiros em docs/models/metodos_de_busca.md. Todos recebem o mesmo
orçamento de avaliações, contado aqui e cumprido à força: DIRECT e SHGO o ultrapassam se
dependerem só das próprias opções.
"""

from collections.abc import Callable, Sequence
from typing import Final

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.optimize import direct, dual_annealing, minimize, shgo
from scipy.stats import norm, qmc

from coreminer.design.schema import SearchMethod

Objective = Callable[[NDArray[np.float64]], float]
Visited = list[tuple[NDArray[np.float64], float]]

DETERMINISTIC = frozenset({"direct", "shgo"})  # ignoram a semente
# Busca local sem derivadas no SHGO e no dual_annealing: o padrão da SciPy estima o gradiente
# por diferenças finitas, que sobre o simulador iterativo e a penalidade reavaliava o mesmo
# ponto dezenas de vezes. Sem limites de propósito: `counted` recorta o passo para a fronteira,
# onde fica o ótimo; com limites o dual_annealing achou menos projetos (medido; ver
# docs/models/metodos_de_busca.md).
LOCAL_METHOD: Final = "Powell"
DESCRIPTIONS: dict[str, str] = {
    "differential_evolution": "scipy.optimize.differential_evolution (polish=False)",
    "direct": "scipy.optimize.direct (variante DIRECT_L, locally_biased=True)",
    "shgo": "scipy.optimize.shgo (amostragem simplicial, busca local Powell)",
    "dual_annealing": "scipy.optimize.dual_annealing (busca local Powell)",
    "bayesian": "busca bayesiana própria: processo gaussiano Matérn 5/2 + melhoria esperada "
    "(experimental)",
}
# Busca bayesiana: parâmetros numéricos, não físicos.
BAYES_LENGTH_SCALES = (0.05, 0.1, 0.2, 0.35, 0.6, 1.0)  # no cubo unitário; escolhida por máxima
# verossimilhança a cada iteração. Reforço da diagonal: 1e-6, e maiores só se a fatoração falhar.
BAYES_NUGGETS = (1e-6, 1e-4, 1e-2)
BAYES_CANDIDATES = 2000  # sorteados no cubo, mais um quarto em volta do melhor ponto


def evaluation_budget(popsize: int, maxiter: int, n_dims: int) -> int:
    """Avaliações nominais de differential_evolution: popsize·dimensões·(maxiter + 1)."""
    return popsize * n_dims * (maxiter + 1)


class _BudgetSpent(Exception):
    pass


def run_search(
    method: SearchMethod,
    objective: Objective,
    bounds: Sequence[tuple[float, float]],
    *,
    seed: int,
    budget: int,
) -> Visited:
    """Minimiza `objective` nas faixas com no máximo `budget` avaliações; os pontos avaliados.

    Cada ponto passa uma vez por `objective` (que registra os viáveis, como na busca padrão).
    differential_evolution não passa por aqui: fica em optimize, com popsize e maxiter.
    """
    if method not in DESCRIPTIONS or method == "differential_evolution":
        raise ValueError(f"método de busca desconhecido aqui: {method}")
    lo, hi = np.array(bounds, dtype=float).T
    visited: Visited = []

    def counted(x: NDArray[np.float64]) -> float:
        if len(visited) >= budget:
            raise _BudgetSpent
        # Garantia: o simulador nunca recebe ponto fora das faixas, qualquer que seja o método.
        point = np.clip(np.asarray(x, dtype=float), lo, hi)
        value = objective(point)
        visited.append((point, value))
        return value

    box = list(zip(lo.tolist(), hi.tolist(), strict=True))
    try:
        match method:
            case "direct":
                direct(counted, box, maxfun=budget)
            case "shgo":  # iters alto: quem para a busca é o orçamento
                shgo(
                    counted,
                    box,
                    iters=budget,
                    minimizer_kwargs={"method": LOCAL_METHOD},
                )
            case "dual_annealing":
                dual_annealing(
                    counted,
                    box,
                    maxfun=budget,
                    rng=seed,
                    minimizer_kwargs={"method": LOCAL_METHOD},
                )
            case "bayesian":
                _bayesian(lambda u: counted(lo + u * (hi - lo)), len(lo), seed, budget)
    except _BudgetSpent:
        pass
    return visited


def _matern52(a: NDArray[np.float64], b: NDArray[np.float64], scale: float) -> NDArray[np.float64]:
    r = np.sqrt(5.0) * np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2) / scale
    out: NDArray[np.float64] = (1 + r + r**2 / 3) * np.exp(-r)
    return out


class _GP:
    """Processo gaussiano de média zero sobre y padronizado; escala por máxima verossimilhança."""

    def __init__(self, x: NDArray[np.float64], y: NDArray[np.float64]) -> None:
        self.x = x
        best = -np.inf
        # Pontos quase repetidos tornam a matriz singular: reforça a diagonal antes de desistir.
        for nugget in BAYES_NUGGETS:
            for scale in BAYES_LENGTH_SCALES:
                k = _matern52(x, x, scale) + nugget * np.eye(len(x))
                try:
                    factor = cho_factor(k, lower=True)
                except np.linalg.LinAlgError:
                    continue
                alpha = cho_solve(factor, y)
                loglik = -0.5 * y @ alpha - np.log(np.diag(factor[0])).sum()
                if loglik > best:
                    best, self.scale, self.factor, self.alpha = loglik, scale, factor, alpha
            if best > -np.inf:
                return
        raise ValueError(
            "Busca bayesiana: o processo gaussiano não pôde ser ajustado (matriz de covariância "
            f"não fatorável mesmo com reforço de diagonal até {BAYES_NUGGETS[-1]:g}). Use outro "
            "método de busca."
        )

    def predict(self, u: NDArray[np.float64]) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        k = _matern52(u, self.x, self.scale)
        v = solve_triangular(self.factor[0], k.T, lower=True)
        var = np.maximum(1.0 - (v**2).sum(axis=0), 1e-12)
        return k @ self.alpha, np.sqrt(var)


def _expected_improvement(gp: _GP, u: NDArray[np.float64], best: float) -> NDArray[np.float64]:
    mu, sd = gp.predict(u)
    z = (best - mu) / sd
    out: NDArray[np.float64] = (best - mu) * norm.cdf(z) + sd * norm.pdf(z)
    return out


def _bayesian(f: Callable[[NDArray[np.float64]], float], dim: int, seed: int, budget: int) -> None:
    """Minimiza f no cubo unitário: hipercubo latino inicial e depois melhoria esperada.

    Os valores passam por log1p sobre a mediana antes do ajuste: as penalidades do projeto
    (pontos inviáveis) são ordens de grandeza maiores e dominariam o processo gaussiano.
    """
    rng = np.random.default_rng(seed)
    x = qmc.LatinHypercube(d=dim, rng=rng).random(min(budget, 2 * dim + 2))
    y = np.array([f(u) for u in x])
    while len(y) < budget:
        shifted = y - y.min()
        z = np.log1p(shifted / (np.median(shifted) + 1e-12))
        z = (z - z.mean()) / (z.std() or 1.0)
        gp = _GP(x, z)
        best = float(z.min())
        near = x[np.argmin(y)] + 0.05 * rng.standard_normal((BAYES_CANDIDATES // 4, dim))
        cand = np.vstack([rng.random((BAYES_CANDIDATES, dim)), np.clip(near, 0, 1)])
        nxt = _maximize_ei(gp, cand, best)
        x = np.vstack([x, nxt])
        y = np.append(y, f(nxt))


def _maximize_ei(gp: _GP, cand: NDArray[np.float64], best: float) -> NDArray[np.float64]:
    """Melhor candidato sorteado, polido por L-BFGS-B no cubo unitário."""

    def negative(u: NDArray[np.float64]) -> float:
        return -float(_expected_improvement(gp, u[None, :], best)[0])

    start = cand[np.argmax(_expected_improvement(gp, cand, best))]
    polished = minimize(negative, start, method="L-BFGS-B", bounds=[(0.0, 1.0)] * len(start))
    out: NDArray[np.float64] = np.clip(polished.x, 0.0, 1.0)
    return out
