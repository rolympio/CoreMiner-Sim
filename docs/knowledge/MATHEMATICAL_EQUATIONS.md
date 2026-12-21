---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Equações Matemáticas Implementadas no CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** Leitura integral de `src/coreminer/sizing.py`, `stream.py`, `solver/*.py`, `calibration.py`, `design/*.py`, `equipments/*.py` e `docs/models/*.md`.

---

## 1. Núcleo Granulométrico e de Polpa (`sizing.py`, `stream.py`)

- **Tamanho representativo (`sizing.py:33-41`):** com aberturas $a_0 > a_1 > \dots > a_{n-1}$, $a_{\text{top}} = a_0^2/a_1$, $a_{\text{bot}} = a_{n-1}^2/a_{n-2}$:
  $$d_0 = \sqrt{a_{\text{top}} a_0}, \qquad d_i = \sqrt{a_{i-1} a_i} \; (1 \le i \le n-1), \qquad d_n = \sqrt{a_{n-1} a_{\text{bot}}}$$
- **Passante acumulada (`sizing.py:43-51`):** $Y_k = \frac{\sum_{i=k+1}^{n} m_i}{\sum_{i=0}^{n} m_i}$ na abertura $a_k$.
- **Interpolação de $P_{80}$ (`sizing.py:53-63`):** no intervalo $[Y_i, Y_{i-1}]$ contendo $p=0{,}8$, $t = (p - Y_{i-1})/(Y_i - Y_{i-1})$, $d_p = a_{i-1}(a_i/a_{i-1})^t$.
- **Densidades e % sólidos (`stream.py:64-83`):**
  $$V_s = \sum_{j} \frac{M_j}{\rho_j}, \quad \rho_s = \frac{M_s}{V_s}, \quad \rho_p = \frac{M_s + W}{V_s + W/\rho_w}\;(\rho_w=1{,}0), \quad C_w = \frac{M_s}{M_s + W}$$

---

## 2. Solver e Convergência (`solver/circuit.py`, `solver/fixed_point.py`)

- **Critério de convergência (`fixed_point.py:53-58`):**
  $$|f_k - x_k| \le \text{atol} + \text{rtol}\cdot\max(|x_k|, |f_k|), \qquad \text{atol}=10^{-11},\; \text{rtol}=10^{-9}$$
- **Substituição amortecida (iteração 1 e fallback, `fixed_point.py:60-64`):** $x_{\text{step}} = x + 0{,}5(f - x)$.
- **Wegstein componente a componente (`fixed_point.py:75-85`):** para $|x-x_0| \ge 10^{-12}$, $s = (f-f_0)/(x-x_0)$, se $s \in [-5, 1)$ então $s \leftarrow \min(s, 0{,}99)$ e:
  $$x_{\text{acc}} = \frac{f - s\,x}{1 - s}$$
  aceito apenas se $0 \le x_{\text{acc}} \le \max(1{,}0,\; 10\max(x,f))$; senão usa $x_{\text{step}}$.
- **Tolerância de balanço global (`circuit.py:196-199`):**
  $$\max\Big(\max_j |\Delta M_j|,\; |\Delta W|\Big) \le (\text{atol} + \text{rtol}\max|x|)\max(1,\text{len}(x)) + 10^{-9}\sum_{s\in\text{feeds}}(M_s + W_s)$$

---

## 3. Cominuição: Britagem, HPGR e Moagem

### 3.1 Britadores (`iron_ore.py`, `comminution.py`)
- **Whiten (`comminution.whiten_crusher`, `iron_ore.py:71-91`):**
  $$p = (I - C)(I - BC)^{-1}f, \quad C_i = 1 - \left[\operatorname{clip}\!\left(\frac{K_2-d_i}{K_2-K_1},0,1\right)\right]^{K_3}, \quad B(x)=\phi x^\gamma + (1-\phi)x^\beta$$
- **Cone CSS (`comminution.cone_crusher`, `comminution.py:726-764`):** recorrência com auto-quebra diagonal $b_{ii}$, $w_i = (f_i + \sum_{l<i} b_{il}q_l)/(1 - b_{ii}C_i)$, $q_i=w_i C_i$, $p_i=w_i(1-C_i)$; potência Bond $P = 10 W_i (P_{80}^{-1/2}-F_{80}^{-1/2})F$.
- **Mandíbula (`jaw_crusher`) e Giratório (`gyratory_crusher`, `comminution.py:799-877`):** curvas empíricas Nordberg $Y(w_s)=1-\exp(-(w_s/a_k)^{a_n})$ em $w_s=\sqrt{d_i d_{i+1}}/\text{OSS}$ com ajuste $Y_{\text{adj}}=\max(Y, Y_{\text{feed}})$.

### 3.2 HPGR (`plant.py`, `comminution.py`)
- **`comminution.hpgr` (`plant.py:68-91`):** $M_{\text{out}} = (1-e)W(K_1,K_2;f) + e\,W(aK_1,aK_2;f)$; $Q = 3600 L(s/1000)U\rho_{\text{flake}}$; $P = E_{\text{sp}} F$.
- **`comminution.hpgr_two_zone` (`comminution.py:949-1008`):** $Q_{\text{cap}}=3{,}6 u D L \rho_f f_m$; pré-britagem $a_{\text{nip},i}=[1+(\mu_{\text{nip}} x_g/x_{\text{up},i})^{\lambda_{\text{nip}}}]^{-1}$; compressão $a_{\text{comp},i}=\min(1,(x_{\text{up},i}/\kappa_m)^{\alpha_{\text{sc}}})$; cascata $PS_{ij}=B_{\text{eff},ij}+\sum_{k=j}^{i-1} B_{\text{eff},ik}PS_{kj}$, $D_{ij}=PS_{ij}aa_i$ ($i>j$), $D_{ii}=aa_i$, $p=Df$.

### 3.3 Moagem (`grinding.py`, `comminution.py`, `plant.py`)
- **BallMill PBM (`grinding.ball_mill_pbm`, `grinding.py:64-74`):** $[I + \tau(I - B)\operatorname{diag}(S)]\,p = f$.
- **Herbst-Fuerstenau (`grinding.ball_mill_hf`, `comminution.py:127-147`):**
  $$S_E(d) = S_{E1}\exp\!\left(\zeta_1\ln d_{\text{mm}} + \zeta_2(\ln d_{\text{mm}})^2\right), \quad s\tau_i = S_E(d_i)\frac{P}{F}, \quad p_i = \frac{f_i + \sum_{j<i} s\tau_j b_{ij}p_j}{1 + s\tau_i}$$
- **Austin 3-CSTR (`grinding.ball_mill_austin`, `comminution.py:222-284`):**
  $$S_i = \frac{A\,(1000 d_{i,\text{m}})^\alpha}{1 + (d_{i,\text{m}}/\mu_{\text{m}})^\Lambda}, \qquad (\tau_1,\tau_2,\tau_3) = (0{,}0137,\, 0{,}2123,\, 0{,}7740)\tau$$
  com pós-classificação opcional na grelha e *overfilling* $S \leftarrow S e^{-1.32(U-1.3)}$ para $F>105{,}5$ kg/s.
- **RodMill (`grinding.rod_mill`, `comminution.py:341-356`):** $v(d)=0{,}9 e^{-c d_{\text{mm}}}+0{,}1$, $S_{\text{eff},i}=S_{\text{Austin}}(d_i)/v(d_i)$, $p = \exp[\tau(B-I)\operatorname{diag}(S_{\text{eff}})]f$.
- **SagMill (`grinding.sag_mill`, `comminution.py:443-664`):** balanço populacional com impacto (*pebbles* + bolas via escala Austin), auto-quebra Tavares-King ($E_{50}=E_{\min,\infty}(1+d_{p0}/d)^\phi$), atrição $\gamma_i=3\kappa$, quebra JKMRC $t_{10}(E_{cs})$, grelha $c_i=1-\exp(-0{,}693(d_i/d_{\text{grate}})^6)$ e potências Austin/Morrell.
- **VerticalMill (`grinding.vertical_mill`, `plant.py:121-141`):** $P_{80}^{-1/2} = F_{80}^{-1/2} + \frac{P/F}{10 f W_i}$ + Rosin-Rammler com $Y=\max(Y_{\text{alvo}}, Y_{\text{feed}})$.

---

## 4. Classificação: Hidrociclones, Peneiras e Elutriador

- **Partição corrigida (`partition_cyclone`, `screen`, `cyclones.py:58-73`):** $E_c(d)=1-\exp(-\ln 2\cdot(d/d_{50c})^m)$, $E(d)=R_w+(1-R_w)E_c(d)$.
- **Plitt SysCAD (`grinding.plitt_cyclone`, `cyclones.py:171-234`, cm, L/min, $C_v$ %):**
  $$\Delta P = F_4\frac{1{,}88\,Q^{1.78}e^{0.0055 C_v}}{D_c^{0.37}D_i^{0.94}h^{0.28}(D_u^2+D_o^2)^{0.87}}, \quad d_{50c} = F_1\frac{50{,}5\,D_c^{0.46}D_i^{0.6}D_o^{1.21}e^{0.063 C_v}}{D_u^{0.71}h^{0.38}Q^{0.45}(\rho_s-1)^{0.5}}$$
  $$S = F_2\frac{1{,}9(D_u/D_o)^{3.31}h^{0.54}(D_u^2+D_o^2)^{0.36}e^{0.0054 C_v}}{H^{0.24}D_c^{1.11}}, \quad R_v=\frac{S}{1+S}\approx R_w, \quad m = F_3\cdot 1{,}94 e^{-1.58 R_v}\!\left(\frac{D_c^2 h}{Q}\right)^{0.15}$$
- **Plitt por Espécie (`classification.plitt_species`, King `CYCL`, `classification.py:591-689`, SI):** inclui $\mu_{\text{rel}}^{0.35}$, $d_{50,j}=d_{50,\text{base}}/|\rho_j-\rho_{sl}|^n$, **$R_f = \operatorname{clip}\!\left(\frac{R_v-\phi R_c}{1-\phi R_c},0,1\right)$** e critério de *roping* Mular-Bhappu.
- **Densidade (`cyclone_density`) e Elutriador (`elutriator`):** $d_{50,j}=d_{50}[(\rho_{\text{ref}}-1)/(\rho_j-1)]^\alpha$ (Lynch/R-R/Logística); $V_t$ Concha-Almendra (1979) + logística em $V_t/V_{50}$.
- **Peneiras (`ideal_screen`, `karra_screen`, `kinetic_screen`, `rogers_screen`):**
  - Karra: $h_t=(h+d_w)\cos(0{,}017\theta)-d_w$, $d_{50}=h_t[Q_{\text{theo}}/(W_{\text{cap}}G)]^{-0.148}$, R-R $\lambda=5{,}846$.
  - Rogers: $c_i=[1+\exp(\alpha(1-(d_i/d_{50})^3))/(d_i/d_{50})]^{-1}$, $E_{\text{over}}=(1-a)c_i+a$.
  - Kinetic: região *crowded* ($\Delta L=0{,}02\text{ m}$) + região separada exponencial + adesão.

---

## 5. Concentração, Desaguamento e Pelotamento

- **Gravítica (`iron_ore.py:142`, `gravity_models.py`):**
  - Tromp logística: $R_j = [1+\exp(\ln 3\cdot(\rho_{50}-\rho_j)/E_p)]^{-1}$.
  - Lynch `PARFN1(x, I)`: $b_2=1{,}099/I$, $(e^{b_2(x-1)}-e^{-b_2})/(e^{b_2(x-1)}+1-2e^{-b_2})$ usada em DMC, Tambor, WOC, Jigue e Mesa.
  - Estratificação (`stratify_mixture`): `BinStratify` analítico (2 espécies) e `N_Stratify` iterativo (101 nós) usados em `ReichertCone` e `JonesWhims`.
  - Espiral 3P: King-Juckes-Stirling (1992) com $W_r(r)$, $\rho_{50}(d,r)$, $I_c(d,r)$ e suspensão $p_s(V_t)$.
- **Flotação (`iron_ore.py:200`, `flotation_magnetic.py:230,375`):**
  - `flotation`: $R_{\text{true},j}=1-(1+k_j\tau)^{-N}$, $R_{\text{tot},j}=R_{\text{true},j}+(1-R_{\text{true},j})e_{\text{ent}}R_w$.
  - `flotation_klimpel`: célula a célula $R_{\text{cell},j}=R_{\infty,j}\frac{k_j\theta}{1+k_j\theta}$ com Newton em $V_{\text{pulp}}=\theta Q_{\text{tails}}(\theta)$.
  - `flotation_king`: $\nu_{ij}=\theta\gamma\phi(d_i)k_j S_b s_{\text{av}}$, $s_{\text{av}}=(1-e^{-w_s})/w_s$, sem arraste hidráulico.
- **Magnética (`flotation_magnetic.py:68,147`):** WDM2 $R_{ij}=(1-\alpha_i)[1-e^{-0.69315(G_{v,j}/G_{v50})^\lambda}]+\alpha_i$; Jones WHIMS via pseudo-densidade de susceptibilidade + `stratify_mixture` em 2 cortes.
- **Desaguamento (`iron_ore.py:268`, `dewatering.py:69,201,363`):**
  - `DewateringScreen`: `TRANSVEL` (Ng 1986) + $W_n = W_{n0} + P t_{\text{res}}^{-q}$ (Ng 1990).
  - `KynchThickener`: $\Psi(C) = V_t C / (1+\sum_k \alpha_k C^{\beta_k})$, fluxo máximo $\Psi_{\max} = \Psi(C_I)-C_I\Psi'(C_I)$, Newton em $C_m > C_I$.
- **Pelotamento (`pelletizing.py:47,89`):** `BallingDisc` Rosin-Rammler $Y(a)=1-\exp(-(a/d_{63})^n)$; `RollerScreen` dois cortes exponenciais em série.

---

## 6. Calibração e Dimensionamento CCDS (`calibration.py`, `design/*.py`)

- **Calibração Plitt (`calibration.py:38-80`):** minimização não ponderada (`least_squares`, `trf`) em $u_i=\ln F_i \in [-\ln 20, \ln 20]$ ($F_i \in [0{,}05, 20]$) sobre resíduos de frações mássicas por classe no underflow, partição de água e erro relativo de pressão (quando informada).
- **Lei de Bond (`design/energy.py:11-29`):** $W = 10 W_i(P_{80}^{-1/2} - F_{80}^{-1/2})$ [kWh/t] (checagem independente).
- **Dimensionamento de Moinho — Bond/Austin (1990, Eq. 6) (`design/mill.py:15-97`):**
  $$P = 7{,}33\,J(1 - 0{,}937 J)\,\phi_c\!\left(1 - \frac{0{,}1}{2^{9 - 10\phi_c}}\right)\rho_b\,L\,D^{2.3} \quad [\text{kW}]$$
  resolvido para $D \in [10^{-3}, 6{,}0]\text{ m}$ via `brentq` com $L/D=1{,}5$, $J=0{,}35$, $\phi_c=0{,}75$, $\rho_b=7{,}8\text{ t/m}^3$.
