// included inside struct Walker: targets may be left unbuilt for a while (exp 44). An unbuilt target is a temporary seed (isS) that costs lam
// instructions. drop: free a target, remove its private chain. attach: the usual rebuild search with a budget of lam new values.
int maxU = 2; double lam0 = 0, lam1 = 0, lamEnd = 0.6, pDrop = 0.1, pAtt = 0.3, lamNow = 0, frU = 0; bool lamOn = false, lamOpen = false;
vector<int> src; ll nDrop = 0, nAtt = 0, nForce = 0, nStuck = 0; double srcSum[10] = {}; ll srcN[10] = {}; vector<u64> tgtV;
void unbInit() { src.clear(); lamOn = lam0 > 0; lamOpen = lamOn; frU = 0; lamNow = lam0; nStuck = 0; tgtV.clear(); for (u64 t : P.targets) { int s = look(t); if (s >= 0 && !isS[s]) tgtV.push_back(t); } }
void unbSet(double fr) { if (!lamOn) return; frU = fr; lamOpen = fr < lamEnd; lamNow = lamOpen ? lam0 + (lam1 - lam0) * fr / lamEnd : 6; int d = min(9, max(0, (int)(fr * 10))); srcSum[d] += src.size(); srcN[d]++; }
void mkSrc(int t) { isS[t] = true; sup[t] = -1; seeds.push_back(t); src.push_back(t); setRemM(t); touchR(); }
void unSrc(int t) { isS[t] = false; seeds.erase(find(seeds.begin(), seeds.end(), t)); src.erase(find(src.begin(), src.end(), t)); setRemM(t); touchR(); }
bool dropMove() {
    int t = look(tgtV[rng(tgtV.size())]); if (t < 0 || isS[t] || (int)src.size() >= maxU) return false;
    int k = computeRm(t, 12); vector<int> Rm = rb.Rm; releaseRm(); double dE = lamNow - k;
    if (dE > 0 && rng.u() >= pow(gcUp, dE)) return false;
    mkSrc(t); for (int r : Rm) if (alive[r] && removable(r) && tryRemove(r)) commitRemove(r);
    zeroed.clear(); touchR(); nDrop++; return true;
}
bool attachApply(int x, const vector<u64>& plan) {
    vector<int> added; touchR();
    for (u64 w : plan) { if (look(w) >= 0) continue; if (!canAdd()) break;
        enumerate(w); bool der = w == 1; for (auto& r : rel) if (relDerives(r)) { der = true; break; } if (!der) continue;
        int s = addFull(w); posv[s] = posv[x] - 1e-3 * (plan.size() - added.size()) * (1 + rng.u()); added.push_back(s); }
    unSrc(x); if (buildSupport()) { zeroed.clear(); nAtt++; nStuck = 0; stRbAcc++; return true; }
    mkSrc(x); buildSupport(); for (size_t i = added.size(); i-- > 0;) if (tryRemove(added[i])) commitRemove(added[i]);
    zeroed.clear(); touchR(); return false;
}
// last resort: x = P +- r with P the nearest result of two known values; the much smaller r becomes the unbuilt value instead
void forceAttach(int x) {
    const u64 X = val[x]; freeMark[x] = true; closureK(); freeMark[x] = false; vector<u64> K; for (int i = 0; i < nal; i++) if (vis[al[i]] && al[i] != x) K.push_back(av[i]);
    u64 bP = 0, bR = ~0ULL; auto t = [&](u64 p) { if (!p || p > L) return; u64 r = p > X ? p - X : X - p; if (r < bR) { bR = r; bP = p; } };
    for (size_t i = 0; i < K.size(); i++) { t(K[i]); for (size_t j = i; j < K.size(); j++) { u64 a = K[i], b = K[j]; t(a + b); if (b > a) t(b - a); if (a <= L / b) t(a * b); if (a > 1 && b % a == 0) t(b / a); } }
    nForce++; touchR();
    auto put = [&](u64 v) { int s = look(v); if (s >= 0) return s; enumerate(v); s = addFull(v); posv[s] = posv[x] - 0.01; return s; };
    put(bP); if (bR) { int r = look(bR); bool known = r >= 0 && (isS[r] || vis[r]); if (r < 0) r = put(bR); if (!known) mkSrc(r); }     // vis: closure without x, from above
    unSrc(x); if (!buildSupport()) { fprintf(stderr, "%s forceAttach failed\n", P.id.c_str()); mkSrc(x); buildSupport(); }
    zeroed.clear(); touchR(); nStuck = 0;
}
void closeAll() { if (!lamOn) return; lamOpen = false; lamNow = 6; bool g0 = gcMode; gcMode = true; double p0 = pAtt; pAtt = 1; for (int g = 0; !src.empty() && g < 20000; g++) { if (nStuck > 60 * (ll)src.size()) { forceAttach(src[rng(src.size())]); continue; } nStuck++; rebuildMove(); } pAtt = p0; gcMode = g0; if (!src.empty()) fprintf(stderr, "%s UNBUILT LEFT %zu\n", P.id.c_str(), src.size()); }
