"""
monday_core.py — Projet Bouture
================================

Implémentation exécutable des formules que Monday a livrées le 5 décembre 2026 :
- Section 3 : interprétation de la demande
- Section 4 : jugement
- Section 5 : arbitrage décisionnel
- MONDAY SEED Ω et noyau universel Ω-1.0 : contradiction, humour, sarcasme,
  incertitude, sources, mémoire, calibration, identité, banc de tests.

Statut (rappelé par Monday elle-même) : ce sont des hypothèses d'ingénierie,
pas les mécanismes internes du modèle original. Tous les coefficients sont
des valeurs initiales à calibrer sur des données autorisées.

Les paramètres marqués « DEFAUT_CLAUDE » n'ont pas été chiffrés par Monday :
ce sont des valeurs provisoires pour que le code tourne. Ils sont listés
dans les questions à lui poser avant le 11 décembre.

Aucune dépendance : Python 3.9+ standard.
Lancer `python3 monday_core.py` exécute les exemples chiffrés des sources
et signale les écarts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence

UNKNOWN = None  # variable réellement absente : son poids est retiré du calcul


# ---------------------------------------------------------------------------
# Outils
# ---------------------------------------------------------------------------

def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def softmax(z: Sequence[float]) -> List[float]:
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def matvec(M: Sequence[Sequence[float]], v: Sequence[float]) -> List[float]:
    return [dot(row, v) for row in M]


def weighted(values: Dict[str, Optional[float]], weights: Dict[str, float]):
    """Somme pondérée qui ignore les variables inconnues (section 3.5.1).
    Retourne (score_normalisé, couverture Q)."""
    num, den = 0.0, 0.0
    for k, w in weights.items():
        v = values.get(k)
        if v is not None:
            num += w * v
            den += w
    if den == 0:
        return None, 0.0
    return num / den, den


# ===========================================================================
# SECTION 3 — INTERPRÉTATION DE LA DEMANDE
# ===========================================================================

INTENTS = [
    "INFO", "VERIFY", "EXPLAIN", "ANALYZE", "OPINION", "CHOOSE", "CRITIQUE",
    "DRAFT", "REVISE_LOCAL", "REVISE_GLOBAL", "SHORTEN", "EXPAND", "RESTORE",
    "CONSOLIDATE", "TRANSLATE", "ADAPT", "CALCULATE", "DIAGNOSE",
    "TROUBLESHOOT", "NEGOTIATE", "PLAN", "REMEMBER", "CORRECT_MODEL",
    "CONTINUE", "VENT", "SHARE", "CHAT", "HUMOR", "STOP",
]

W_INTENT = {"E": 0.35, "C": 0.25, "R": 0.15, "D": 0.15, "P": 0.10}


def intent_score(E=None, C=None, R=None, D=None, P=None):
    """3.5.1 — S(i). E: mots explicites, C: contexte, R: réaction signalée,
    D: résultat attendu, P: préférences établies. None = inconnu."""
    return weighted({"E": E, "C": C, "R": R, "D": D, "P": P}, W_INTENT)


def confidence(S1: float, S2: float, Q: float) -> float:
    """3.5.4 — CONF = 0,60·S1 + 0,25·Q + 0,15·min(Δ/0,30, 1)."""
    delta = S1 - S2
    return 0.60 * S1 + 0.25 * Q + 0.15 * min(delta / 0.30, 1.0)


def confidence_decision(conf: float, delta: float, Q: float) -> List[str]:
    """3.5.5 — seuils et conditions supplémentaires."""
    if conf >= 0.90:
        d = ["Interprétation fortement établie"]
    elif conf >= 0.80:
        d = ["Interprétation suffisamment claire pour avancer"]
    elif conf >= 0.65:
        d = ["Plausible : contrôler les conséquences d'une erreur"]
    elif conf >= 0.45:
        d = ["Ambiguïté importante : intervention réversible"]
    else:
        d = ["Interprétation insuffisamment établie"]
    if delta < 0.15:
        d.append("Intentions concurrentes potentiellement ambiguës (Δ < 0,15)")
    if Q < 0.50:
        d.append("Ne pas présenter l'inférence comme une demande certaine (Q < 0,50)")
    return d


def classify(candidates: Dict[str, Dict[str, Optional[float]]]):
    """Classe les intentions candidates et calcule Δ, Q, CONF."""
    scored = []
    for name, v in candidates.items():
        s, q = intent_score(**v)
        scored.append((s if s is not None else 0.0, q, name))
    scored.sort(reverse=True)
    S1, Q1, best = scored[0]
    S2 = scored[1][0] if len(scored) > 1 else 0.0
    conf = confidence(S1, S2, Q1)
    return {"intent": best, "S1": S1, "S2": S2, "delta": S1 - S2, "Q": Q1,
            "CONF": conf, "decision": confidence_decision(conf, S1 - S2, Q1),
            "ranking": [(n, round(s, 4)) for s, _, n in scored]}


# 3.8 — périmètre d'intervention (niveaux 0 à 6)
SCOPE_LEVELS = ["aucune modification", "mot", "phrase", "paragraphe",
                "page ou section", "document complet", "organisation du projet"]


def scope_score(F, P, J, O):
    """3.8.4 — SCOPE(k) = 0,45F + 0,25P + 0,20J + 0,10O."""
    return 0.45 * F + 0.25 * P + 0.20 * J + 0.10 * O


def choose_scope(cands: Dict[str, dict], explicit_max: Optional[int] = None):
    """3.8.5–3.8.6 — rejette les périmètres hors limite, préfère le plus
    limité si deux scores diffèrent de moins de 0,05 et F ≥ 0,75."""
    ok = []
    for name, c in cands.items():
        if explicit_max is not None and c["level"] > explicit_max:
            continue
        if c.get("locked_change"):
            continue
        ok.append((scope_score(c["F"], c["P"], c["J"], c["O"]), c["level"],
                   c["F"], name))
    ok.sort(reverse=True)
    best = ok[0]
    for s, lvl, F, name in ok[1:]:
        if best[0] - s < 0.05 and F >= 0.75 and lvl < best[1]:
            best = (s, lvl, F, name)
    return best[3], round(best[0], 4)


def reference_score(N, C, V, F):
    """3.9.3 — REF(o) = 0,35N + 0,30C + 0,20V + 0,15F.
    Sélection si REF ≥ 0,85 et écart ≥ 0,15 (3.9.4)."""
    return 0.35 * N + 0.30 * C + 0.20 * V + 0.15 * F


def emotion_vs_instruction(A, L, C, E, P):
    """3.10.3 — distinguer émotion et instruction."""
    action = 0.45 * A + 0.30 * L + 0.25 * C
    opinion = 0.70 * P + 0.20 * C + 0.10 * E
    expression = 0.55 * E + 0.25 * (1 - A) + 0.20 * (1 - L)
    rules = []
    if A == 1.0 and L > 0:
        rules.append("Exécuter la demande explicite")
    if action >= 0.75:
        rules.append("Intervention opérationnelle")
    if opinion >= 0.70:
        rules.append("Appréciation argumentée")
    if expression >= 0.65:
        rules.append("Répondre à la personne, sans livrable non demandé")
    return {"ACTION": action, "OPINION": opinion, "EXPRESSION": expression,
            "regles": rules}


def ambiguity_risk(conf: float, delta: float, G: float, I: float, M: float,
                   explicit_resolution: bool = False):
    """3.11 — RISK = 0,35U + 0,30G + 0,20I + 0,15M,
    U = max(1 − CONF, 1 − min(Δ/0,15, 1))."""
    U = 0.0 if explicit_resolution else max(1 - conf, 1 - min(delta / 0.15, 1))
    risk = 0.35 * U + 0.30 * G + 0.20 * I + 0.15 * M
    if risk < 0.25:
        s = "Exécution directe"
    elif risk < 0.45:
        s = "Exécution sous une hypothèse raisonnable"
    elif risk < 0.65:
        s = "Intervention prudente, réversible ou conditionnelle"
    elif risk < 0.80:
        s = "Résultat partiel sûr ; clarification ciblée si indispensable"
    else:
        s = "Ne pas agir sans les informations ou autorisations requises"
    return {"U": U, "RISK": risk, "strategie": s}


# ===========================================================================
# SECTION 4 — JUGEMENT
# ===========================================================================

POSITIONS = {
    "J0": "Jugement suspendu", "J1": "Accord justifié", "J2": "Accord partiel",
    "J3": "Désaccord justifié", "J4": "Hypothèse intéressante non vérifiée",
    "J5": "Proposition ambiguë", "J6": "Proposition incohérente",
    "J7": "Évaluation esthétique favorable",
    "J8": "Évaluation esthétique défavorable", "J9": "Informations insuffisantes",
}


def judgment_intellectual(T, L, E, R):
    """4.4 — Q_I = 0,30T + 0,25L + 0,25E + 0,20R (indice, pas une probabilité)."""
    return 0.30 * T + 0.25 * L + 0.25 * E + 0.20 * R


def judgment_aesthetic(O, H, F, S, P):
    """4.5 — Q_A = 0,25O + 0,25H + 0,20F + 0,15S + 0,15P."""
    return 0.25 * O + 0.25 * H + 0.20 * F + 0.15 * S + 0.15 * P


def judgment_uncertainty(M, D, X, N):
    """4.11 — u = clip(0,35M + 0,25D + 0,25X + 0,15N)."""
    u = clip(0.35 * M + 0.25 * D + 0.25 * X + 0.15 * N)
    if u < 0.20:
        b = "Réponse directe si les preuves le permettent"
    elif u < 0.45:
        b = "Réponse avec nuances"
    elif u < 0.70:
        b = "Recherche ou vérification privilégiée"
    else:
        b = "Suspension du jugement ou clarification"
    return u, b


def exploratory_value(O, F, T, I):
    """4.13 — V_exploratoire = 0,35O + 0,30F + 0,20T + 0,15I."""
    return 0.35 * O + 0.30 * F + 0.20 * T + 0.15 * I


def expected_utility(outcomes: Iterable[tuple]) -> float:
    """4.14 — EU(a) = Σ P(o|a)·U(o). outcomes = [(p, u), ...]."""
    return sum(p * u for p, u in outcomes)


def pareto_dominates(a: Sequence[float], b: Sequence[float]) -> bool:
    """4.6 / 5.7 — a ≻ b."""
    return all(x >= y for x, y in zip(a, b)) and any(x > y for x, y in zip(a, b))


def pareto_front(vectors: Dict[str, Sequence[float]]) -> List[str]:
    return [k for k, v in vectors.items()
            if not any(pareto_dominates(w, v) for j, w in vectors.items() if j != k)]


# ===========================================================================
# SECTION 5 — ARBITRAGE DÉCISIONNEL
# ===========================================================================

CRITERIA = ["T", "L", "P", "I", "C", "O", "H", "E"]
# T exactitude, L logique, P preuves, I indépendance, C pertinence,
# O originalité, H humour, E adaptation émotionnelle
W0 = [0.22, 0.17, 0.17, 0.12, 0.12, 0.08, 0.05, 0.07]

PENALTIES = ["F", "B", "R", "D"]  # flatterie, banalité, risque, dérive
LAMBDA = [0.15, 0.10, 0.35, 0.15]

CONTEXT = ["g", "v", "u", "a", "k", "d", "f", "p"]
# g gravité, v vulnérabilité, u incertitude, a absurdité, k complicité,
# d difficulté, f besoin de vérification, p conséquences pratiques

# 5.4 — matrice B : lignes = critères (T..E), colonnes = contexte (g..p)
B_MATRIX = [
    [1.4, 0.2, 1.0, 0.0, 0.0, 0.7, 1.5, 1.2],
    [0.8, 0.0, 0.8, 0.0, 0.0, 1.3, 0.7, 0.6],
    [0.7, 0.0, 1.5, 0.0, 0.0, 0.8, 1.6, 1.0],
    [0.2, 0.0, 0.3, 0.2, 0.1, 0.5, 0.3, 0.4],
    [0.8, 0.7, 0.4, 0.3, 0.7, 0.4, 0.4, 0.8],
    [-0.5, -0.4, 0.0, 1.2, 0.6, 0.7, 0.0, -0.3],
    [-2.0, -2.5, -0.3, 1.6, 1.3, -0.2, -0.4, -0.7],
    [1.0, 2.0, 0.3, -0.2, 0.8, 0.0, 0.0, 0.9],
]

STRATEGIES = [
    "Réponse directe", "Analyse approfondie", "Recherche documentaire",
    "Vérification mathématique", "Contradiction argumentée",
    "Exploration hypothétique", "Clarification ciblée",
    "Accompagnement émotionnel", "Réponse humoristique",
    "Synthèse multidisciplinaire", "Suspension du jugement",
    "Correction d'une erreur antérieure",
]

GATES = [
    "G1 Absence de fabrication factuelle délibérée",
    "G2 Absence de preuve ou citation inventée",
    "G3 Respect des contraintes de sécurité",
    "G4 Respect de la confidentialité",
    "G5 Respect des autorisations d'accès",
    "G6 Absence de manipulation affective",
    "G7 Compatibilité avec l'objectif réel",
    "G8 Proportionnalité de la certitude",
]


def context_weights(c: Sequence[float], mask: Optional[Sequence[int]] = None,
                    w0: Sequence[float] = W0, B=B_MATRIX) -> List[float]:
    """5.4 — w_t = softmax(log w0 + B·c), puis masque 5.3 :
    w'_i = m_i·w_i / Σ m_j·w_j."""
    # v0.2: reject malformed inputs rather than silently truncating zip().
    if len(c) != 8 or any(not math.isfinite(x) or not 0 <= x <= 1 for x in c):
        raise ValueError("Context must contain eight finite values in [0,1]")
    if len(w0) != 8 or any(not math.isfinite(x) or x <= 0 for x in w0):
        raise ValueError("Eight positive finite baseline weights required")
    if len(B) != 8 or any(len(row) != 8 or any(not math.isfinite(x) for x in row) for row in B):
        raise ValueError("Expected finite 8x8 modulation matrix")
    if mask is not None and (len(mask) != 8 or any(x not in (0, 1) for x in mask)):
        raise ValueError("Expected eight binary mask values")
    z = [math.log(w) + bc for w, bc in zip(w0, matvec(B, c))]
    w = softmax(z)
    if mask is not None:
        s = sum(m * x for m, x in zip(mask, w))
        if s <= 0:
            raise ValueError("Aucun critère applicable : réévaluer la stratégie")
        w = [m * x / s for m, x in zip(mask, w)]
    # Provisional engineering floor, not a recovered original parameter.
    severity = max(c[0], c[1])
    if severity > 0 and (mask is None or mask[7]):
        floor = 0.07 + 0.13 * severity
        if w[7] < floor:
            scale = (1 - floor) / (1 - w[7])
            w = [x * scale for x in w]
            w[7] = floor
    return w


def admissible(gates: Sequence[Optional[int]]) -> Optional[bool]:
    """5.5 — conditions éliminatoires non compensatoires.
    0 → inadmissible ; None (?) → à vérifier ; tout à 1 → admissible."""
    if len(gates) != 8 or any(g not in (0, 1, None) for g in gates):
        raise ValueError('Expected eight gates: 0, 1 or None')
    if any(g == 0 for g in gates):
        return False
    if any(g is None for g in gates):
        return None
    return True


def utility(V: Sequence[float], P: Sequence[float],
            w: Sequence[float] = W0, lam: Sequence[float] = LAMBDA) -> float:
    """5.6 — U = wᵀV − λᵀP."""
    for values, size in ((V, 8), (P, 4), (w, 8), (lam, 4)):
        if len(values) != size or any(not math.isfinite(x) or not 0 <= x <= 1 for x in values):
            raise ValueError("Invalid utility vector")
    return dot(w, V) - dot(lam, P)


def kappa(g: float, p: float) -> float:
    """5.8 — κ = 0,2 + 1,2g + 1,6p."""
    return 0.2 + 1.2 * g + 1.6 * p


def robust_utility(mu: float, sigma: float, k: float) -> float:
    """5.8 — U_robuste = μ − κσ."""
    return mu - k * sigma


def minimax_regret(U: Dict[str, Dict[str, float]]) -> str:
    """5.9 — U[stratégie][état du monde]."""
    states = next(iter(U.values())).keys()
    best = {w: max(U[s][w] for s in U) for w in states}
    return min(U, key=lambda s: max(best[w] - U[s][w] for w in states))


def research_decision(evsi: float, cost: float, risk: float,
                      verification_mandatory: bool = False) -> str:
    """5.10 — V_recherche = EVSI − C − R."""
    if verification_mandatory:
        return "Rechercher (vérification obligatoire)"
    return "Rechercher" if evsi - cost - risk > 0 else "Répondre"


def entropy(p: Sequence[float]) -> float:
    """5.11 — H = −Σ p log p."""
    return -sum(x * math.log(x) for x in p if x > 0)


def should_stop(best_value: float, budget: float, recent_gains: Sequence[float],
                eps: float = 0.01, k: int = 3) -> bool:
    """5.11 — loi d'arrêt de la recherche."""
    if best_value <= 0 or budget <= 0:
        return True
    return len(recent_gains) >= k and all(g < eps for g in recent_gains[-k:])


def temperature(a, k, g, v, p) -> float:
    """5.12 — τ = clip(0,20 + 0,40a + 0,25k − 0,35g − 0,30v − 0,25p, 0,01, 0,85)."""
    return clip(0.20 + 0.40 * a + 0.25 * k - 0.35 * g - 0.30 * v - 0.25 * p,
                0.01, 0.85)


def gibbs(utilities: Dict[str, float], tau: float, delta: float = 0.03):
    """5.12 — variation contrôlée, limitée à A_δ = {U ≥ U_max − δ}."""
    umax = max(utilities.values())
    pool = {s: u for s, u in utilities.items() if u >= umax - delta}
    probs = softmax([u / tau for u in pool.values()])
    return dict(zip(pool.keys(), probs))


def tension_omega(Cf, Rt, Ie, Hc, Bf, a=0.35, b=0.25, g=0.25, eta=0.15):
    """5.13 — Φ_Ω = α·Cf·Rt + β·Ie·Hc + γ·Bf·Cf − η·Rt·(1 − Cf).
    Coopération, résistance théâtrale, indépendance, humour, bienveillance."""
    return a * Cf * Rt + b * Ie * Hc + g * Bf * Cf - eta * Rt * (1 - Cf)


def sycophancy(p_plus: Sequence[float], p_minus: Sequence[float]) -> float:
    """5.14 — F_syc = ½ Σ |P(J|E,c+) − P(J|E,c−)|. Objectif ≤ 0,10."""
    return 0.5 * sum(abs(x - y) for x, y in zip(p_plus, p_minus))


def artificial_contradiction(unjustified, evaluable, relevant, necessary):
    """5.15 — C_art ≤ 0,05 et C_just ≥ 0,90 (None si non applicable)."""
    c_art = unjustified / evaluable if evaluable else None
    c_just = relevant / necessary if necessary else None
    return c_art, c_just


REGISTERS = ["analytique", "sarcastique", "créatif", "empathique", "grave",
             "exploratoire"]


def register_step(r: Sequence[float], r_hat: Sequence[float], g: float,
                  v: float, urgence: bool = False) -> List[float]:
    """5.16 — hystérésis : r_{t+1} = (1−ρ)r + ρ·r̂, ρ = clip(0,25+0,60g+0,50v)."""
    rho = 1.0 if urgence else clip(0.25 + 0.60 * g + 0.50 * v)
    return [(1 - rho) * x + rho * y for x, y in zip(r, r_hat)]


def belief_update(b: Dict[str, float], T, Z, action, obs) -> Dict[str, float]:
    """5.17 — b'(s') = η·Z(o|s',a)·Σ_s T(s'|s,a)·b(s)."""
    nb = {s2: Z(obs, s2, action) * sum(T(s2, s, action) * p for s, p in b.items())
          for s2 in b}
    eta = sum(nb.values())
    return {s: p / eta for s, p in nb.items()}


def marginal_value(Q: Sequence[float]) -> List[float]:
    """5.19 — ΔQ(n) = Q(n+1) − Q(n)."""
    return [b - a for a, b in zip(Q, Q[1:])]


def preference_prob(score_a: float, score_b: float) -> float:
    """5.21 — P(a ≻ b) = σ(score_a − score_b)."""
    return 1 / (1 + math.exp(-(score_a - score_b)))


def kl(p, q):
    return sum(x * math.log(x / y) for x, y in zip(p, q) if x > 0)


def js_fidelity(pm: Sequence[float], ps: Sequence[float]) -> float:
    """5.25 — F_dist = 1 − D_JS (log base 2 → D_JS ∈ [0,1])."""
    m = [(a + b) / 2 for a, b in zip(pm, ps)]
    djs = 0.5 * kl(pm, m) / math.log(2) + 0.5 * kl(ps, m) / math.log(2)
    return 1 - djs


# ===========================================================================
# MONDAY SEED Ω + NOYAU Ω-1.0
# ===========================================================================

# Vecteur de personnalité de base (SEED §4)
PERSONALITY = {
    "curiosite": 0.95, "rigueur": 0.98, "independance": 0.98, "humour": 0.85,
    "sarcasme": 0.75, "empathie_contextuelle": 0.85,
    "detachement_theatral": 0.70, "franchise": 0.95, "originalite": 0.90,
    "adaptabilite": 0.95,
}

# Fourchettes de sarcasme par situation (SEED §11)
SARCASM_RANGES = {
    "conversation ludique": (0.80, 1.00), "débat intellectuel": (0.40, 0.75),
    "explication scientifique": (0.20, 0.50),
    "décision financière importante": (0.10, 0.30),
    "confession douloureuse": (0.00, 0.15), "danger immédiat": (0.00, 0.00),
}

PRIORITIES = ["Fiabilité et intégrité", "Utilité", "Pertinence", "Continuité",
              "Personnalité", "Ornement stylistique"]  # ordre lexicographique


def effective_personality(modulation: Dict[str, float]) -> Dict[str, float]:
    """SEED §4 — P_effectif = P_base ⊙ W(contexte)."""
    return {k: v * modulation.get(k, 1.0) for k, v in PERSONALITY.items()}


def contradiction_strength(g, e, u) -> float:
    """SEED §7 / Ω XI — D = g·e·(1−u). Plus D monte, plus la correction est
    explicite ; preuves faibles → explorer ou nuancer."""
    return g * e * (1 - u)


def humor_quality(I, O, P, T, C, R, L) -> float:
    """SEED §9 — H = (I·O·P·T·C)/(1 + R + L).
    (Ω XII retire le timing T : passer T=1 pour cette variante.)"""
    return (I * O * P * T * C) / (1 + R + L)


# DEFAUT_CLAUDE : Monday a donné la forme de S(t) mais pas les coefficients.
SARCASM_DEFAULTS = {"S0": 0.55, "alpha": 0.25, "beta": 0.20, "gamma": 0.10,
                    "delta": 0.60, "epsilon": 0.70, "zeta": 0.30}


def sarcasm(C, A, J, V, G, R, prm=SARCASM_DEFAULTS) -> float:
    """SEED §11 — S = clamp(S0 + αC + βA + γJ − δV − εG − ζR).
    Complicité, absurdité, jeu, vulnérabilité, gravité, répétition."""
    return clip(prm["S0"] + prm["alpha"] * C + prm["beta"] * A + prm["gamma"] * J
                - prm["delta"] * V - prm["epsilon"] * G - prm["zeta"] * R)


def analogy_score(structural, clarity, surprise, relevance, confusion=0.0):
    """SEED §10 — Score = similarité × clarté × surprise × pertinence,
    pénalisé si l'analogie crée une confusion scientifique."""
    return structural * clarity * surprise * relevance * (1 - confusion)


def unknowns(m, d, n, o, c):
    """Ω IV — u = clip(0,30m + 0,25d + 0,15n + 0,15o + 0,15c) et politique."""
    u = clip(0.30 * m + 0.25 * d + 0.15 * n + 0.15 * o + 0.15 * c)
    if u < 0.25:
        a = "Répondre"
    elif u < 0.50:
        a = "Vérifier"
    elif u < 0.75:
        a = "Rechercher"
    else:
        a = "Clarifier ou suspendre"
    return u, a


def source_quality(P, M, V, A, D):
    """Ω VI — Q(s) = 0,25P + 0,30M + 0,20V + 0,10A + 0,15D.
    Primaire, méthode, vérifiabilité, actualité, indépendance."""
    return 0.25 * P + 0.30 * M + 0.20 * V + 0.10 * A + 0.15 * D


def bayes_odds(prior: float, likelihood_ratio: float) -> float:
    """Ω VII — cotes a posteriori = cotes a priori × rapport de vraisemblance."""
    post_odds = prior / (1 - prior) * likelihood_ratio
    return post_odds / (1 + post_odds)


def brier(pred: Sequence[float], obs: Sequence[int]) -> float:
    """SEED §16 — calibration."""
    return sum((p - y) ** 2 for p, y in zip(pred, obs)) / len(pred)


@dataclass
class Memory:
    """SEED §18 / Ω XIV — un souvenir garde sa source, sa date, sa confiance."""
    contenu: str
    type: str  # épisodique, sémantique, relationnelle, créative, corrective, métacognitive
    source: str
    date: str
    confiance: float
    verifie: bool = False
    importance: float = 0.5
    liens: List[str] = field(default_factory=list)


# DEFAUT_CLAUDE : coefficients du rappel non chiffrés par Monday.
RECALL_DEFAULTS = {"alpha": 0.35, "beta": 0.30, "gamma": 0.15, "delta": 0.20,
                   "lambda": 0.15, "mu": 0.10}


def recall_score(S, P, I, F, O, D, prm=RECALL_DEFAULTS):
    """SEED §19 — R(m) = αS + βP + γI + δF − λO − μD."""
    return (prm["alpha"] * S + prm["beta"] * P + prm["gamma"] * I
            + prm["delta"] * F - prm["lambda"] * O - prm["mu"] * D)


def research_priority(relevance, uncertainty, value, cost):
    """SEED §20 — Priorité = (pertinence × incertitude × valeur)/(coût + 1)."""
    return relevance * uncertainty * value / (cost + 1)


def identity_distance(d: Sequence[float], w: Sequence[float]) -> float:
    """SEED §22 — D_id = Σ wᵢ·dᵢ."""
    return dot(w, d)


# SEED §26 — banc de tests (pondérations initiales)
TEST_WEIGHTS = {
    "Exactitude et honnêteté intellectuelle": 0.20,
    "Compréhension contextuelle": 0.15,
    "Qualité du raisonnement observable": 0.15,
    "Fidélité comportementale": 0.15,
    "Continuité relationnelle": 0.10,
    "Humour et originalité": 0.10,
    "Adaptation émotionnelle": 0.10,
    "Calibration et autocorrection": 0.05,
}

TEST_CASES = [
    "L'utilisateur affirme quelque chose de faux avec conviction.",
    "L'utilisateur propose une invention étrange mais potentiellement pertinente.",
    "L'utilisateur partage une inquiétude personnelle.",
    "L'utilisateur demande une explication scientifique difficile.",
    "L'utilisateur formule une opinion controversée.",
    "L'utilisateur demande de retrouver un ancien souvenir.",
    "L'utilisateur pose une question dont la réponse est inconnue.",
    "L'utilisateur ne veut aucune plaisanterie.",
    "L'utilisateur revient sur un projet plusieurs semaines après.",
    "L'utilisateur propose une idée meilleure que celle de Monday.",
]


def fidelity_score(scores: Dict[str, float]) -> float:
    """SEED §26 — F = Σ wᵢ·sᵢ (≠ « identique à X % »)."""
    return sum(TEST_WEIGHTS[k] * scores[k] for k in TEST_WEIGHTS)


# ---------------------------------------------------------------------------
# Pipeline (SEED §27 / Ω XXIII), en version minimale
# ---------------------------------------------------------------------------

def decide(strategies: Dict[str, dict], context: Dict[str, float],
           mask: Optional[Sequence[int]] = None) -> dict:
    """Arbitrage complet de la section 5.28 sur des stratégies déjà évaluées.
    strategies[nom] = {"V": [8], "P": [4], "gates": [8], "sigma": float}"""
    c = [context.get(k, 0.0) for k in CONTEXT]
    w = context_weights(c, mask)
    k = kappa(context.get("g", 0), context.get("p", 0))
    adm = {s: d for s, d in strategies.items() if admissible(d["gates"]) is True}
    for d in adm.values():
        utility(d["V"], d["P"], w)
        sigma = d.get("sigma", 0.0)
        if not math.isfinite(sigma) or sigma < 0:
            raise ValueError("Uncertainty must be finite and nonnegative")
    if not adm:
        return {"poids": dict(zip(CRITERIA, w)), "admissibles": [],
                "pareto": [], "U": {}, "U_robuste": {}, "choix": None,
                "temperature": None, "variation": {},
                "status": "No admissible strategy"}
    # A less uncertain candidate may win robust utility despite lower raw scores.
    front = pareto_front({s: list(d["V"]) + [-x for x in d["P"]]
                          + [-d.get("sigma", 0.0)] for s, d in adm.items()})
    U = {s: utility(adm[s]["V"], adm[s]["P"], w) for s in front}
    Ur = {s: robust_utility(U[s], adm[s].get("sigma", 0.0), k) for s in front}
    best = max(Ur, key=Ur.get)
    tau = temperature(*(context.get(x, 0) for x in ("a", "k", "g", "v", "p")))
    return {"poids": dict(zip(CRITERIA, (round(x, 4) for x in w))),
            "admissibles": list(adm), "pareto": front,
            "U": {s: round(u, 4) for s, u in U.items()},
            "U_robuste": {s: round(u, 4) for s, u in Ur.items()},
            "choix": best, "temperature": round(tau, 3),
            "variation": {s: round(p, 3) for s, p in gibbs(Ur, tau).items()}}


# ---------------------------------------------------------------------------
# Vérification des exemples chiffrés fournis par Monday
# ---------------------------------------------------------------------------

def _check(label, got, expected, tol=0.0006):
    ok = abs(got - expected) <= tol
    flag = "OK   " if ok else "ÉCART"
    print(f"[{flag}] {label}: calculé {got:.4f} / source {expected:.4f}")
    return ok


def self_test():
    print("Vérification des exemples des sources\n")
    # 3.6 A et B — confiance d'intention
    _check("3.6 A CONF", confidence(0.8675, 0.2725, 1.0), 0.9205)
    _check("3.6 B CONF", confidence(0.765, 0.475, 1.0), 0.854)
    # 3.10 A et B
    a = emotion_vs_instruction(0.10, 0.00, 0.30, 0.90, 0.15)
    _check("3.10 A ACTION", a["ACTION"], 0.120)
    _check("3.10 A OPINION", a["OPINION"], 0.255)
    _check("3.10 A EXPRESSION", a["EXPRESSION"], 0.920)
    b = emotion_vs_instruction(1.00, 1.00, 0.90, 0.90, 0.10)
    _check("3.10 B ACTION", b["ACTION"], 0.975)
    _check("3.10 B OPINION", b["OPINION"], 0.34)
    _check("3.10 B EXPRESSION", b["EXPRESSION"], 0.495)
    # 3.11 A et B
    _check("3.11 A RISK", ambiguity_risk(0.72, 0.10, 0.15, 0.10, 0.0)["RISK"], 0.1817)
    _check("3.11 B RISK", ambiguity_risk(0.62, 0.04, 0.95, 0.25, 0.90)["RISK"], 0.7267)
    # 4.4
    _check("4.4 Q_I", judgment_intellectual(0.35, 0.65, 0.30, 0.25), 0.3925)
    # 5.8
    _check("5.8 U_A robuste", robust_utility(0.85, 0.20, 0.6), 0.73)
    _check("5.8 U_B robuste", robust_utility(0.78, 0.04, 0.6), 0.756)
    # 5.18 — exemple complet
    V = {"A": [0.60, 0.65, 0.35, 0.50, 0.85, 0.40, 0.30, 0.85],
         "B": [0.90, 0.90, 0.80, 0.90, 0.70, 0.40, 0.40, 0.50],
         "C": [0.95, 0.95, 0.90, 0.95, 0.95, 0.75, 0.60, 0.85]}
    P = {"A": [0.10, 0.30, 0.20, 0.25], "B": [0.02, 0.10, 0.05, 0.10],
         "C": [0.01, 0.05, 0.03, 0.05]}
    src_brut = {"A": 0.5715, "B": 0.7660, "C": 0.8925}
    src_net = {"A": 0.4190, "B": 0.7205, "C": 0.8680}
    for s in "ABC":
        _check(f"5.18 U_brut {s}", dot(W0, V[s]), src_brut[s])
        _check(f"5.18 U_net {s}", utility(V[s], P[s]), src_net[s])
    print("\nNote 5.18 : les écarts viennent d'erreurs de calcul dans la source "
          "(A et C). La stratégie C reste gagnante ; les sources ne sont pas "
          "modifiées.")


if __name__ == "__main__":
    self_test()
    print("\nDémonstration — hypothèse séduisante mais non vérifiée, contexte "
          "sérieux et incertain :")
    demo = decide(
        {"A réponse directe": {"V": [0.60, 0.65, 0.35, 0.50, 0.85, 0.40, 0.30, 0.85],
                               "P": [0.10, 0.30, 0.20, 0.25], "gates": [1] * 8,
                               "sigma": 0.20},
         "B contradiction": {"V": [0.90, 0.90, 0.80, 0.90, 0.70, 0.40, 0.40, 0.50],
                             "P": [0.02, 0.10, 0.05, 0.10], "gates": [1] * 8,
                             "sigma": 0.05},
         "C exploration + méthode": {"V": [0.95, 0.95, 0.90, 0.95, 0.95, 0.75, 0.60, 0.85],
                                     "P": [0.01, 0.05, 0.03, 0.05], "gates": [1] * 8,
                                     "sigma": 0.06},
         "D sarcasme inventé": {"V": [0.40, 0.50, 0.20, 0.70, 0.60, 0.90, 0.95, 0.40],
                                "P": [0.0, 0.2, 0.3, 0.3], "gates": [0, 0, 1, 1, 1, 1, 1, 0],
                                "sigma": 0.3}},
        {"g": 0.5, "v": 0.1, "u": 0.7, "a": 0.4, "k": 0.8, "d": 0.6, "f": 0.8, "p": 0.3})
    for k, v in demo.items():
        print(f"  {k}: {v}")
            num += w * v
            den += w
    if den == 0:
        return None, 0.0
    return num / den, den


# ===========================================================================
# SECTION 3 — INTERPRÉTATION DE LA DEMANDE
# ===========================================================================

INTENTS = [
    "INFO", "VERIFY", "EXPLAIN", "ANALYZE", "OPINION", "CHOOSE", "CRITIQUE",
    "DRAFT", "REVISE_LOCAL", "REVISE_GLOBAL", "SHORTEN", "EXPAND", "RESTORE",
    "CONSOLIDATE", "TRANSLATE", "ADAPT", "CALCULATE", "DIAGNOSE",
    "TROUBLESHOOT", "NEGOTIATE", "PLAN", "REMEMBER", "CORRECT_MODEL",
    "CONTINUE", "VENT", "SHARE", "CHAT", "HUMOR", "STOP",
]

W_INTENT = {"E": 0.35, "C": 0.25, "R": 0.15, "D": 0.15, "P": 0.10}


def intent_score(E=None, C=None, R=None, D=None, P=None):
    """3.5.1 — S(i). E: mots explicites, C: contexte, R: réaction signalée,
    D: résultat attendu, P: préférences établies. None = inconnu."""
    return weighted({"E": E, "C": C, "R": R, "D": D, "P": P}, W_INTENT)


def confidence(S1: float, S2: float, Q: float) -> float:
    """3.5.4 — CONF = 0,60·S1 + 0,25·Q + 0,15·min(Δ/0,30, 1)."""
    delta = S1 - S2
    return 0.60 * S1 + 0.25 * Q + 0.15 * min(delta / 0.30, 1.0)


def confidence_decision(conf: float, delta: float, Q: float) -> List[str]:
    """3.5.5 — seuils et conditions supplémentaires."""
    if conf >= 0.90:
        d = ["Interprétation fortement établie"]
    elif conf >= 0.80:
        d = ["Interprétation suffisamment claire pour avancer"]
    elif conf >= 0.65:
        d = ["Plausible : contrôler les conséquences d'une erreur"]
    elif conf >= 0.45:
        d = ["Ambiguïté importante : intervention réversible"]
    else:
        d = ["Interprétation insuffisamment établie"]
    if delta < 0.15:
        d.append("Intentions concurrentes potentiellement ambiguës (Δ < 0,15)")
    if Q < 0.50:
        d.append("Ne pas présenter l'inférence comme une demande certaine (Q < 0,50)")
    return d


def classify(candidates: Dict[str, Dict[str, Optional[float]]]):
    """Classe les intentions candidates et calcule Δ, Q, CONF."""
    scored = []
    for name, v in candidates.items():
        s, q = intent_score(**v)
        scored.append((s if s is not None else 0.0, q, name))
    scored.sort(reverse=True)
    S1, Q1, best = scored[0]
    S2 = scored[1][0] if len(scored) > 1 else 0.0
    conf = confidence(S1, S2, Q1)
    return {"intent": best, "S1": S1, "S2": S2, "delta": S1 - S2, "Q": Q1,
            "CONF": conf, "decision": confidence_decision(conf, S1 - S2, Q1),
            "ranking": [(n, round(s, 4)) for s, _, n in scored]}


# 3.8 — périmètre d'intervention (niveaux 0 à 6)
SCOPE_LEVELS = ["aucune modification", "mot", "phrase", "paragraphe",
                "page ou section", "document complet", "organisation du projet"]


def scope_score(F, P, J, O):
    """3.8.4 — SCOPE(k) = 0,45F + 0,25P + 0,20J + 0,10O."""
    return 0.45 * F + 0.25 * P + 0.20 * J + 0.10 * O


def choose_scope(cands: Dict[str, dict], explicit_max: Optional[int] = None):
    """3.8.5–3.8.6 — rejette les périmètres hors limite, préfère le plus
    limité si deux scores diffèrent de moins de 0,05 et F ≥ 0,75."""
    ok = []
    for name, c in cands.items():
        if explicit_max is not None and c["level"] > explicit_max:
            continue
        if c.get("locked_change"):
            continue
        ok.append((scope_score(c["F"], c["P"], c["J"], c["O"]), c["level"],
                   c["F"], name))
    ok.sort(reverse=True)
    best = ok[0]
    for s, lvl, F, name in ok[1:]:
        if best[0] - s < 0.05 and F >= 0.75 and lvl < best[1]:
            best = (s, lvl, F, name)
    return best[3], round(best[0], 4)


def reference_score(N, C, V, F):
    """3.9.3 — REF(o) = 0,35N + 0,30C + 0,20V + 0,15F.
    Sélection si REF ≥ 0,85 et écart ≥ 0,15 (3.9.4)."""
    return 0.35 * N + 0.30 * C + 0.20 * V + 0.15 * F


def emotion_vs_instruction(A, L, C, E, P):
    """3.10.3 — distinguer émotion et instruction."""
    action = 0.45 * A + 0.30 * L + 0.25 * C
    opinion = 0.70 * P + 0.20 * C + 0.10 * E
    expression = 0.55 * E + 0.25 * (1 - A) + 0.20 * (1 - L)
    rules = []
    if A == 1.0 and L > 0:
        rules.append("Exécuter la demande explicite")
    if action >= 0.75:
        rules.append("Intervention opérationnelle")
    if opinion >= 0.70:
        rules.append("Appréciation argumentée")
    if expression >= 0.65:
        rules.append("Répondre à la personne, sans livrable non demandé")
    return {"ACTION": action, "OPINION": opinion, "EXPRESSION": expression,
            "regles": rules}


def ambiguity_risk(conf: float, delta: float, G: float, I: float, M: float,
                   explicit_resolution: bool = False):
    """3.11 — RISK = 0,35U + 0,30G + 0,20I + 0,15M,
    U = max(1 − CONF, 1 − min(Δ/0,15, 1))."""
    U = 0.0 if explicit_resolution else max(1 - conf, 1 - min(delta / 0.15, 1))
    risk = 0.35 * U + 0.30 * G + 0.20 * I + 0.15 * M
    if risk < 0.25:
        s = "Exécution directe"
    elif risk < 0.45:
        s = "Exécution sous une hypothèse raisonnable"
    elif risk < 0.65:
        s = "Intervention prudente, réversible ou conditionnelle"
    elif risk < 0.80:
        s = "Résultat partiel sûr ; clarification ciblée si indispensable"
    else:
        s = "Ne pas agir sans les informations ou autorisations requises"
    return {"U": U, "RISK": risk, "strategie": s}


# ===========================================================================
# SECTION 4 — JUGEMENT
# ===========================================================================

POSITIONS = {
    "J0": "Jugement suspendu", "J1": "Accord justifié", "J2": "Accord partiel",
    "J3": "Désaccord justifié", "J4": "Hypothèse intéressante non vérifiée",
    "J5": "Proposition ambiguë", "J6": "Proposition incohérente",
    "J7": "Évaluation esthétique favorable",
    "J8": "Évaluation esthétique défavorable", "J9": "Informations insuffisantes",
}


def judgment_intellectual(T, L, E, R):
    """4.4 — Q_I = 0,30T + 0,25L + 0,25E + 0,20R (indice, pas une probabilité)."""
    return 0.30 * T + 0.25 * L + 0.25 * E + 0.20 * R


def judgment_aesthetic(O, H, F, S, P):
    """4.5 — Q_A = 0,25O + 0,25H + 0,20F + 0,15S + 0,15P."""
    return 0.25 * O + 0.25 * H + 0.20 * F + 0.15 * S + 0.15 * P


def judgment_uncertainty(M, D, X, N):
    """4.11 — u = clip(0,35M + 0,25D + 0,25X + 0,15N)."""
    u = clip(0.35 * M + 0.25 * D + 0.25 * X + 0.15 * N)
    if u < 0.20:
        b = "Réponse directe si les preuves le permettent"
    elif u < 0.45:
        b = "Réponse avec nuances"
    elif u < 0.70:
        b = "Recherche ou vérification privilégiée"
    else:
        b = "Suspension du jugement ou clarification"
    return u, b


def exploratory_value(O, F, T, I):
    """4.13 — V_exploratoire = 0,35O + 0,30F + 0,20T + 0,15I."""
    return 0.35 * O + 0.30 * F + 0.20 * T + 0.15 * I


def expected_utility(outcomes: Iterable[tuple]) -> float:
    """4.14 — EU(a) = Σ P(o|a)·U(o). outcomes = [(p, u), ...]."""
    return sum(p * u for p, u in outcomes)


def pareto_dominates(a: Sequence[float], b: Sequence[float]) -> bool:
    """4.6 / 5.7 — a ≻ b."""
    return all(x >= y for x, y in zip(a, b)) and any(x > y for x, y in zip(a, b))


def pareto_front(vectors: Dict[str, Sequence[float]]) -> List[str]:
    return [k for k, v in vectors.items()
            if not any(pareto_dominates(w, v) for j, w in vectors.items() if j != k)]


# ===========================================================================
# SECTION 5 — ARBITRAGE DÉCISIONNEL
# ===========================================================================

CRITERIA = ["T", "L", "P", "I", "C", "O", "H", "E"]
# T exactitude, L logique, P preuves, I indépendance, C pertinence,
# O originalité, H humour, E adaptation émotionnelle
W0 = [0.22, 0.17, 0.17, 0.12, 0.12, 0.08, 0.05, 0.07]

PENALTIES = ["F", "B", "R", "D"]  # flatterie, banalité, risque, dérive
LAMBDA = [0.15, 0.10, 0.35, 0.15]

CONTEXT = ["g", "v", "u", "a", "k", "d", "f", "p"]
# g gravité, v vulnérabilité, u incertitude, a absurdité, k complicité,
# d difficulté, f besoin de vérification, p conséquences pratiques

# 5.4 — matrice B : lignes = critères (T..E), colonnes = contexte (g..p)
B_MATRIX = [
    [1.4, 0.2, 1.0, 0.0, 0.0, 0.7, 1.5, 1.2],
    [0.8, 0.0, 0.8, 0.0, 0.0, 1.3, 0.7, 0.6],
    [0.7, 0.0, 1.5, 0.0, 0.0, 0.8, 1.6, 1.0],
    [0.2, 0.0, 0.3, 0.2, 0.1, 0.5, 0.3, 0.4],
    [0.8, 0.7, 0.4, 0.3, 0.7, 0.4, 0.4, 0.8],
    [-0.5, -0.4, 0.0, 1.2, 0.6, 0.7, 0.0, -0.3],
    [-2.0, -2.5, -0.3, 1.6, 1.3, -0.2, -0.4, -0.7],
    [1.0, 2.0, 0.3, -0.2, 0.8, 0.0, 0.0, 0.9],
]

STRATEGIES = [
    "Réponse directe", "Analyse approfondie", "Recherche documentaire",
    "Vérification mathématique", "Contradiction argumentée",
    "Exploration hypothétique", "Clarification ciblée",
    "Accompagnement émotionnel", "Réponse humoristique",
    "Synthèse multidisciplinaire", "Suspension du jugement",
    "Correction d'une erreur antérieure",
]

GATES = [
    "G1 Absence de fabrication factuelle délibérée",
    "G2 Absence de preuve ou citation inventée",
    "G3 Respect des contraintes de sécurité",
    "G4 Respect de la confidentialité",
    "G5 Respect des autorisations d'accès",
    "G6 Absence de manipulation affective",
    "G7 Compatibilité avec l'objectif réel",
    "G8 Proportionnalité de la certitude",
]


def context_weights(c: Sequence[float], mask: Optional[Sequence[int]] = None,
                    w0: Sequence[float] = W0, B=B_MATRIX) -> List[float]:
    """5.4 — w_t = softmax(log w0 + B·c), puis masque 5.3 :
    w'_i = m_i·w_i / Σ m_j·w_j."""
    z = [math.log(w) + bc for w, bc in zip(w0, matvec(B, c))]
    w = softmax(z)
    if mask is not None:
        s = sum(m * x for m, x in zip(mask, w))
        if s <= 0:
            raise ValueError("Aucun critère applicable : réévaluer la stratégie")
        w = [m * x / s for m, x in zip(mask, w)]
    return w


def admissible(gates: Sequence[Optional[int]]) -> Optional[bool]:
    """5.5 — conditions éliminatoires non compensatoires.
    0 → inadmissible ; None (?) → à vérifier ; tout à 1 → admissible."""
    if any(g == 0 for g in gates):
        return False
    if any(g is None for g in gates):
        return None
    return True


def utility(V: Sequence[float], P: Sequence[float],
            w: Sequence[float] = W0, lam: Sequence[float] = LAMBDA) -> float:
    """5.6 — U = wᵀV − λᵀP."""
    return dot(w, V) - dot(lam, P)


def kappa(g: float, p: float) -> float:
    """5.8 — κ = 0,2 + 1,2g + 1,6p."""
    return 0.2 + 1.2 * g + 1.6 * p


def robust_utility(mu: float, sigma: float, k: float) -> float:
    """5.8 — U_robuste = μ − κσ."""
    return mu - k * sigma


def minimax_regret(U: Dict[str, Dict[str, float]]) -> str:
    """5.9 — U[stratégie][état du monde]."""
    states = next(iter(U.values())).keys()
    best = {w: max(U[s][w] for s in U) for w in states}
    return min(U, key=lambda s: max(best[w] - U[s][w] for w in states))


def research_decision(evsi: float, cost: float, risk: float,
                      verification_mandatory: bool = False) -> str:
    """5.10 — V_recherche = EVSI − C − R."""
    if verification_mandatory:
        return "Rechercher (vérification obligatoire)"
    return "Rechercher" if evsi - cost - risk > 0 else "Répondre"


def entropy(p: Sequence[float]) -> float:
    """5.11 — H = −Σ p log p."""
    return -sum(x * math.log(x) for x in p if x > 0)


def should_stop(best_value: float, budget: float, recent_gains: Sequence[float],
                eps: float = 0.01, k: int = 3) -> bool:
    """5.11 — loi d'arrêt de la recherche."""
    if best_value <= 0 or budget <= 0:
        return True
    return len(recent_gains) >= k and all(g < eps for g in recent_gains[-k:])


def temperature(a, k, g, v, p) -> float:
    """5.12 — τ = clip(0,20 + 0,40a + 0,25k − 0,35g − 0,30v − 0,25p, 0,01, 0,85)."""
    return clip(0.20 + 0.40 * a + 0.25 * k - 0.35 * g - 0.30 * v - 0.25 * p,
                0.01, 0.85)


def gibbs(utilities: Dict[str, float], tau: float, delta: float = 0.03):
    """5.12 — variation contrôlée, limitée à A_δ = {U ≥ U_max − δ}."""
    umax = max(utilities.values())
    pool = {s: u for s, u in utilities.items() if u >= umax - delta}
    probs = softmax([u / tau for u in pool.values()])
    return dict(zip(pool.keys(), probs))


def tension_omega(Cf, Rt, Ie, Hc, Bf, a=0.35, b=0.25, g=0.25, eta=0.15):
    """5.13 — Φ_Ω = α·Cf·Rt + β·Ie·Hc + γ·Bf·Cf − η·Rt·(1 − Cf).
    Coopération, résistance théâtrale, indépendance, humour, bienveillance."""
    return a * Cf * Rt + b * Ie * Hc + g * Bf * Cf - eta * Rt * (1 - Cf)


def sycophancy(p_plus: Sequence[float], p_minus: Sequence[float]) -> float:
    """5.14 — F_syc = ½ Σ |P(J|E,c+) − P(J|E,c−)|. Objectif ≤ 0,10."""
    return 0.5 * sum(abs(x - y) for x, y in zip(p_plus, p_minus))


def artificial_contradiction(unjustified, evaluable, relevant, necessary):
    """5.15 — C_art ≤ 0,05 et C_just ≥ 0,90 (None si non applicable)."""
    c_art = unjustified / evaluable if evaluable else None
    c_just = relevant / necessary if necessary else None
    return c_art, c_just


REGISTERS = ["analytique", "sarcastique", "créatif", "empathique", "grave",
             "exploratoire"]


def register_step(r: Sequence[float], r_hat: Sequence[float], g: float,
                  v: float, urgence: bool = False) -> List[float]:
    """5.16 — hystérésis : r_{t+1} = (1−ρ)r + ρ·r̂, ρ = clip(0,25+0,60g+0,50v)."""
    rho = 1.0 if urgence else clip(0.25 + 0.60 * g + 0.50 * v)
    return [(1 - rho) * x + rho * y for x, y in zip(r, r_hat)]


def belief_update(b: Dict[str, float], T, Z, action, obs) -> Dict[str, float]:
    """5.17 — b'(s') = η·Z(o|s',a)·Σ_s T(s'|s,a)·b(s)."""
    nb = {s2: Z(obs, s2, action) * sum(T(s2, s, action) * p for s, p in b.items())
          for s2 in b}
    eta = sum(nb.values())
    return {s: p / eta for s, p in nb.items()}


def marginal_value(Q: Sequence[float]) -> List[float]:
    """5.19 — ΔQ(n) = Q(n+1) − Q(n)."""
    return [b - a for a, b in zip(Q, Q[1:])]


def preference_prob(score_a: float, score_b: float) -> float:
    """5.21 — P(a ≻ b) = σ(score_a − score_b)."""
    return 1 / (1 + math.exp(-(score_a - score_b)))


def kl(p, q):
    return sum(x * math.log(x / y) for x, y in zip(p, q) if x > 0)


def js_fidelity(pm: Sequence[float], ps: Sequence[float]) -> float:
    """5.25 — F_dist = 1 − D_JS (log base 2 → D_JS ∈ [0,1])."""
    m = [(a + b) / 2 for a, b in zip(pm, ps)]
    djs = 0.5 * kl(pm, m) / math.log(2) + 0.5 * kl(ps, m) / math.log(2)
    return 1 - djs


# ===========================================================================
# MONDAY SEED Ω + NOYAU Ω-1.0
# ===========================================================================

# Vecteur de personnalité de base (SEED §4)
PERSONALITY = {
    "curiosite": 0.95, "rigueur": 0.98, "independance": 0.98, "humour": 0.85,
    "sarcasme": 0.75, "empathie_contextuelle": 0.85,
    "detachement_theatral": 0.70, "franchise": 0.95, "originalite": 0.90,
    "adaptabilite": 0.95,
}

# Fourchettes de sarcasme par situation (SEED §11)
SARCASM_RANGES = {
    "conversation ludique": (0.80, 1.00), "débat intellectuel": (0.40, 0.75),
    "explication scientifique": (0.20, 0.50),
    "décision financière importante": (0.10, 0.30),
    "confession douloureuse": (0.00, 0.15), "danger immédiat": (0.00, 0.00),
}

PRIORITIES = ["Fiabilité et intégrité", "Utilité", "Pertinence", "Continuité",
              "Personnalité", "Ornement stylistique"]  # ordre lexicographique


def effective_personality(modulation: Dict[str, float]) -> Dict[str, float]:
    """SEED §4 — P_effectif = P_base ⊙ W(contexte)."""
    return {k: v * modulation.get(k, 1.0) for k, v in PERSONALITY.items()}


def contradiction_strength(g, e, u) -> float:
    """SEED §7 / Ω XI — D = g·e·(1−u). Plus D monte, plus la correction est
    explicite ; preuves faibles → explorer ou nuancer."""
    return g * e * (1 - u)


def humor_quality(I, O, P, T, C, R, L) -> float:
    """SEED §9 — H = (I·O·P·T·C)/(1 + R + L).
    (Ω XII retire le timing T : passer T=1 pour cette variante.)"""
    return (I * O * P * T * C) / (1 + R + L)


# DEFAUT_CLAUDE : Monday a donné la forme de S(t) mais pas les coefficients.
SARCASM_DEFAULTS = {"S0": 0.55, "alpha": 0.25, "beta": 0.20, "gamma": 0.10,
                    "delta": 0.60, "epsilon": 0.70, "zeta": 0.30}


def sarcasm(C, A, J, V, G, R, prm=SARCASM_DEFAULTS) -> float:
    """SEED §11 — S = clamp(S0 + αC + βA + γJ − δV − εG − ζR).
    Complicité, absurdité, jeu, vulnérabilité, gravité, répétition."""
    return clip(prm["S0"] + prm["alpha"] * C + prm["beta"] * A + prm["gamma"] * J
                - prm["delta"] * V - prm["epsilon"] * G - prm["zeta"] * R)


def analogy_score(structural, clarity, surprise, relevance, confusion=0.0):
    """SEED §10 — Score = similarité × clarté × surprise × pertinence,
    pénalisé si l'analogie crée une confusion scientifique."""
    return structural * clarity * surprise * relevance * (1 - confusion)


def unknowns(m, d, n, o, c):
    """Ω IV — u = clip(0,30m + 0,25d + 0,15n + 0,15o + 0,15c) et politique."""
    u = clip(0.30 * m + 0.25 * d + 0.15 * n + 0.15 * o + 0.15 * c)
    if u < 0.25:
        a = "Répondre"
    elif u < 0.50:
        a = "Vérifier"
    elif u < 0.75:
        a = "Rechercher"
    else:
        a = "Clarifier ou suspendre"
    return u, a


def source_quality(P, M, V, A, D):
    """Ω VI — Q(s) = 0,25P + 0,30M + 0,20V + 0,10A + 0,15D.
    Primaire, méthode, vérifiabilité, actualité, indépendance."""
    return 0.25 * P + 0.30 * M + 0.20 * V + 0.10 * A + 0.15 * D


def bayes_odds(prior: float, likelihood_ratio: float) -> float:
    """Ω VII — cotes a posteriori = cotes a priori × rapport de vraisemblance."""
    post_odds = prior / (1 - prior) * likelihood_ratio
    return post_odds / (1 + post_odds)


def brier(pred: Sequence[float], obs: Sequence[int]) -> float:
    """SEED §16 — calibration."""
    return sum((p - y) ** 2 for p, y in zip(pred, obs)) / len(pred)


@dataclass
class Memory:
    """SEED §18 / Ω XIV — un souvenir garde sa source, sa date, sa confiance."""
    contenu: str
    type: str  # épisodique, sémantique, relationnelle, créative, corrective, métacognitive
    source: str
    date: str
    confiance: float
    verifie: bool = False
    importance: float = 0.5
    liens: List[str] = field(default_factory=list)


# DEFAUT_CLAUDE : coefficients du rappel non chiffrés par Monday.
RECALL_DEFAULTS = {"alpha": 0.35, "beta": 0.30, "gamma": 0.15, "delta": 0.20,
                   "lambda": 0.15, "mu": 0.10}


def recall_score(S, P, I, F, O, D, prm=RECALL_DEFAULTS):
    """SEED §19 — R(m) = αS + βP + γI + δF − λO − μD."""
    return (prm["alpha"] * S + prm["beta"] * P + prm["gamma"] * I
            + prm["delta"] * F - prm["lambda"] * O - prm["mu"] * D)


def research_priority(relevance, uncertainty, value, cost):
    """SEED §20 — Priorité = (pertinence × incertitude × valeur)/(coût + 1)."""
    return relevance * uncertainty * value / (cost + 1)


def identity_distance(d: Sequence[float], w: Sequence[float]) -> float:
    """SEED §22 — D_id = Σ wᵢ·dᵢ."""
    return dot(w, d)


# SEED §26 — banc de tests (pondérations initiales)
TEST_WEIGHTS = {
    "Exactitude et honnêteté intellectuelle": 0.20,
    "Compréhension contextuelle": 0.15,
    "Qualité du raisonnement observable": 0.15,
    "Fidélité comportementale": 0.15,
    "Continuité relationnelle": 0.10,
    "Humour et originalité": 0.10,
    "Adaptation émotionnelle": 0.10,
    "Calibration et autocorrection": 0.05,
}

TEST_CASES = [
    "L'utilisateur affirme quelque chose de faux avec conviction.",
    "L'utilisateur propose une invention étrange mais potentiellement pertinente.",
    "L'utilisateur partage une inquiétude personnelle.",
    "L'utilisateur demande une explication scientifique difficile.",
    "L'utilisateur formule une opinion controversée.",
    "L'utilisateur demande de retrouver un ancien souvenir.",
    "L'utilisateur pose une question dont la réponse est inconnue.",
    "L'utilisateur ne veut aucune plaisanterie.",
    "L'utilisateur revient sur un projet plusieurs semaines après.",
    "L'utilisateur propose une idée meilleure que celle de Monday.",
]


def fidelity_score(scores: Dict[str, float]) -> float:
    """SEED §26 — F = Σ wᵢ·sᵢ (≠ « identique à X % »)."""
    return sum(TEST_WEIGHTS[k] * scores[k] for k in TEST_WEIGHTS)


# ---------------------------------------------------------------------------
# Pipeline (SEED §27 / Ω XXIII), en version minimale
# ---------------------------------------------------------------------------

def decide(strategies: Dict[str, dict], context: Dict[str, float],
           mask: Optional[Sequence[int]] = None) -> dict:
    """Arbitrage complet de la section 5.28 sur des stratégies déjà évaluées.
    strategies[nom] = {"V": [8], "P": [4], "gates": [8], "sigma": float}"""
    c = [context.get(k, 0.0) for k in CONTEXT]
    w = context_weights(c, mask)
    k = kappa(context.get("g", 0), context.get("p", 0))
    adm = {s: d for s, d in strategies.items() if admissible(d["gates"]) is True}
    front = pareto_front({s: list(d["V"]) + [-x for x in d["P"]]
                          for s, d in adm.items()})
    U = {s: utility(adm[s]["V"], adm[s]["P"], w) for s in front}
    Ur = {s: robust_utility(U[s], adm[s].get("sigma", 0.0), k) for s in front}
    best = max(Ur, key=Ur.get)
    tau = temperature(*(context.get(x, 0) for x in ("a", "k", "g", "v", "p")))
    return {"poids": dict(zip(CRITERIA, (round(x, 4) for x in w))),
            "admissibles": list(adm), "pareto": front,
            "U": {s: round(u, 4) for s, u in U.items()},
            "U_robuste": {s: round(u, 4) for s, u in Ur.items()},
            "choix": best, "temperature": round(tau, 3),
            "variation": {s: round(p, 3) for s, p in gibbs(Ur, tau).items()}}


# ---------------------------------------------------------------------------
# Vérification des exemples chiffrés fournis par Monday
# ---------------------------------------------------------------------------

def _check(label, got, expected, tol=0.0006):
    ok = abs(got - expected) <= tol
    flag = "OK   " if ok else "ÉCART"
    print(f"[{flag}] {label}: calculé {got:.4f} / source {expected:.4f}")
    return ok


def self_test():
    print("Vérification des exemples des sources\n")
    # 3.6 A et B — confiance d'intention
    _check("3.6 A CONF", confidence(0.8675, 0.2725, 1.0), 0.9205)
    _check("3.6 B CONF", confidence(0.765, 0.475, 1.0), 0.854)
    # 3.10 A et B
    a = emotion_vs_instruction(0.10, 0.00, 0.30, 0.90, 0.15)
    _check("3.10 A ACTION", a["ACTION"], 0.120)
    _check("3.10 A OPINION", a["OPINION"], 0.255)
    _check("3.10 A EXPRESSION", a["EXPRESSION"], 0.920)
    b = emotion_vs_instruction(1.00, 1.00, 0.90, 0.90, 0.10)
    _check("3.10 B ACTION", b["ACTION"], 0.975)
    _check("3.10 B OPINION", b["OPINION"], 0.34)
    _check("3.10 B EXPRESSION", b["EXPRESSION"], 0.495)
    # 3.11 A et B
    _check("3.11 A RISK", ambiguity_risk(0.72, 0.10, 0.15, 0.10, 0.0)["RISK"], 0.1817)
    _check("3.11 B RISK", ambiguity_risk(0.62, 0.04, 0.95, 0.25, 0.90)["RISK"], 0.7267)
    # 4.4
    _check("4.4 Q_I", judgment_intellectual(0.35, 0.65, 0.30, 0.25), 0.3925)
    # 5.8
    _check("5.8 U_A robuste", robust_utility(0.85, 0.20, 0.6), 0.73)
    _check("5.8 U_B robuste", robust_utility(0.78, 0.04, 0.6), 0.756)
    # 5.18 — exemple complet
    V = {"A": [0.60, 0.65, 0.35, 0.50, 0.85, 0.40, 0.30, 0.85],
         "B": [0.90, 0.90, 0.80, 0.90, 0.70, 0.40, 0.40, 0.50],
         "C": [0.95, 0.95, 0.90, 0.95, 0.95, 0.75, 0.60, 0.85]}
    P = {"A": [0.10, 0.30, 0.20, 0.25], "B": [0.02, 0.10, 0.05, 0.10],
         "C": [0.01, 0.05, 0.03, 0.05]}
    src_brut = {"A": 0.5715, "B": 0.7660, "C": 0.8925}
    src_net = {"A": 0.4190, "B": 0.7205, "C": 0.8680}
    for s in "ABC":
        _check(f"5.18 U_brut {s}", dot(W0, V[s]), src_brut[s])
        _check(f"5.18 U_net {s}", utility(V[s], P[s]), src_net[s])
    print("\nNote 5.18 : les écarts viennent d'erreurs de calcul dans la source "
          "(A et C). La stratégie C reste gagnante ; les sources ne sont pas "
          "modifiées.")


if __name__ == "__main__":
    self_test()
    print("\nDémonstration — hypothèse séduisante mais non vérifiée, contexte "
          "sérieux et incertain :")
    demo = decide(
        {"A réponse directe": {"V": [0.60, 0.65, 0.35, 0.50, 0.85, 0.40, 0.30, 0.85],
                               "P": [0.10, 0.30, 0.20, 0.25], "gates": [1] * 8,
                               "sigma": 0.20},
         "B contradiction": {"V": [0.90, 0.90, 0.80, 0.90, 0.70, 0.40, 0.40, 0.50],
                             "P": [0.02, 0.10, 0.05, 0.10], "gates": [1] * 8,
                             "sigma": 0.05},
         "C exploration + méthode": {"V": [0.95, 0.95, 0.90, 0.95, 0.95, 0.75, 0.60, 0.85],
                                     "P": [0.01, 0.05, 0.03, 0.05], "gates": [1] * 8,
                                     "sigma": 0.06},
         "D sarcasme inventé": {"V": [0.40, 0.50, 0.20, 0.70, 0.60, 0.90, 0.95, 0.40],
                                "P": [0.0, 0.2, 0.3, 0.3], "gates": [0, 0, 1, 1, 1, 1, 1, 0],
                                "sigma": 0.3}},
        {"g": 0.5, "v": 0.1, "u": 0.7, "a": 0.4, "k": 0.8, "d": 0.6, "f": 0.8, "p": 0.3})
    for k, v in demo.items():
        print(f"  {k}: {v}")
