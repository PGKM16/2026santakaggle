// swap: is the early small-value dictionary of a best program generic or tuned? (exp 22)
// Dictionary = everything the best program builds before its first target (m values). Arms:
//   ctrl  the original dictionary     rnd<i>  i-th random dictionary: m one-op values matched position by position on bit length
//   none  starts only
// The rest is rebuilt by the Grow constructor with NO access to the reference: a target it cannot reach is charged FAIL ops.
// usage: swap SECS NDICT SEED < P-blocks ; output: id arm m tours mean-cost best-cost mean-stuck used-dictionary-values
#define main elf_main
#include "elf.cpp"
#undef main
static const int FAIL = 7;

static vector<pair<u64, Rec>> randomDict(const Puzzle& p, const vector<pair<u64, Rec>>& ref, int m, mt19937_64& rng) {
    vector<u64> v(p.starts); unordered_set<u64> in(v.begin(), v.end()), T(p.targets.begin(), p.targets.end());
    vector<pair<u64, Rec>> out;
    for (int i = 0; i < m; i++) {
        int want = 64 - __builtin_clzll(ref[i].first), bd = 99, n = 0; pair<u64, Rec> pick{};
        for (int s = 0; s < 6000; s++) {
            u64 a = v[rng() % v.size()], b = v[rng() % v.size()], r; char op = "+-*/"[rng() % 4];
            if (!apply(op, a, b, p.lim, r) || r < 1 || in.count(r) || T.count(r)) continue;
            int d = abs(64 - __builtin_clzll(r) - want);
            if (d < bd) { bd = d; n = 0; }
            if (d == bd && rng() % ++n == 0) pick = {r, {op, a, b}};
        }
        if (bd == 99) break;
        v.push_back(pick.first); in.insert(pick.first); out.push_back(pick);
    }
    return out;
}

int main(int argc, char** argv) {
    double secs = atof(argv[1]); int nd = atoi(argv[2]); u64 seed = atoll(argv[3]);
    Puzzle p;
    while (readPuzzle(cin, p)) {
        mt19937_64 rng(seed * 0x9E3779B97F4A7C15ULL ^ hash<string>{}(p.id));
        auto ref = prune(p, recipesOf(p)); unordered_set<u64> T(p.targets.begin(), p.targets.end());
        int m = 0; while (m < (int)ref.size() && !T.count(ref[m].first)) m++;
        auto arm = [&](const string& name, const vector<pair<u64, Rec>>& dict, double budget) {
            Grow G(p, ref, rng); G.deepLevels = 3; G.deepTargets = 8;
            for (u64 t : G.T) { G.refCone[t] = {t}; G.refRec[t] = {'+', p.starts[0], p.starts[0]}; }   // stub: costs 1, plus FAIL-1 below
            G.ref = dict; G.pmin = G.pmax = 1.0;
            double sum = 0, stuck = 0, used = 0; int best = 1 << 30, n = 0; auto t0 = chrono::steady_clock::now();
            while (n < 3 || chrono::duration<double>(chrono::steady_clock::now() - t0).count() < budget) {
                long f0 = G.fbs; auto sol = G.tour(); int f = G.fbs - f0, c = sol.size() + (FAIL - 1) * f;
                unordered_set<u64> D; for (auto& x : dict) D.insert(x.first);
                for (auto& x : sol) used += D.count(x.first);
                sum += c; stuck += f; best = min(best, c); n++;
            }
            printf("%s %s %d %d %.2f %d %.2f %.1f %zu\n", p.id.c_str(), name.c_str(), m, n, sum / n, best, stuck / n, used / n, ref.size()); fflush(stdout);
        };
        arm("ctrl", {ref.begin(), ref.begin() + m}, 3 * secs);
        for (int i = 0; i < nd; i++) arm("rnd" + to_string(i), randomDict(p, ref, m, rng), secs);
        arm("none", {}, secs);
    }
}
