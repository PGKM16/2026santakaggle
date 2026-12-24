// dictfeas (exp Q29): can a fast completion judge an early dictionary?
// Dictionary = everything the bank program builds before its first target (m values).
// Arms: ctrl (original), c1_<v> / c3_<v> (1 or 3 leaf values replaced by random one-op values of the same bit length),
//       rnd_<v> (random size-matched dictionary, as exp 22).
// Every completion is a Grow tour with the dictionary forced in and no reference fallback (a stuck target costs FAIL).
// usage: dictfeas TOURS NVAR SEED < P-blocks ; output per tour: id arm cost stuck seconds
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

// replace k leaf values (not an operand of a later dictionary value) by a random one-op value of the same bit length,
// built from the starts and the dictionary values before it
static vector<pair<u64, Rec>> mutateDict(const Puzzle& p, vector<pair<u64, Rec>> d, int k, mt19937_64& rng) {
    unordered_set<u64> T(p.targets.begin(), p.targets.end());
    for (int rep = 0; rep < k; rep++) {
        unordered_set<u64> used; for (auto& [v, r] : d) { used.insert(r.a); used.insert(r.b); }
        vector<int> leaves; for (int i = 0; i < (int)d.size(); i++) if (!used.count(d[i].first)) leaves.push_back(i);
        if (leaves.empty()) break;
        int i = leaves[rng() % leaves.size()];
        vector<u64> v(p.starts); for (int j = 0; j < i; j++) v.push_back(d[j].first);
        unordered_set<u64> in; for (auto& x : d) in.insert(x.first); for (u64 s : p.starts) in.insert(s);
        int want = 64 - __builtin_clzll(d[i].first), bd = 99, n = 0; pair<u64, Rec> pick{};
        for (int s = 0; s < 6000; s++) {
            u64 a = v[rng() % v.size()], b = v[rng() % v.size()], r; char op = "+-*/"[rng() % 4];
            if (!apply(op, a, b, p.lim, r) || r < 1 || in.count(r) || T.count(r)) continue;
            int dd = abs(64 - __builtin_clzll(r) - want);
            if (dd < bd) { bd = dd; n = 0; }
            if (dd == bd && rng() % ++n == 0) pick = {r, {op, a, b}};
        }
        if (bd != 99) d[i] = pick;
    }
    return d;
}

int main(int argc, char** argv) {
    int tours = atoi(argv[1]), nv = atoi(argv[2]); u64 seed = atoll(argv[3]);
    Puzzle p;
    while (readPuzzle(cin, p)) {
        mt19937_64 rng(seed * 0x9E3779B97F4A7C15ULL ^ hash<string>{}(p.id));
        auto ref = prune(p, recipesOf(p)); unordered_set<u64> T(p.targets.begin(), p.targets.end());
        int m = 0; while (m < (int)ref.size() && !T.count(ref[m].first)) m++;
        vector<pair<u64, Rec>> orig(ref.begin(), ref.begin() + m);
        printf("# %s m %d ref %zu\n", p.id.c_str(), m, ref.size());
        auto arm = [&](const string& name, const vector<pair<u64, Rec>>& dict) {
            Grow G(p, ref, rng); G.deepLevels = 3; G.deepTargets = 8;
            for (u64 t : G.T) { G.refCone[t] = {t}; G.refRec[t] = {'+', p.starts[0], p.starts[0]}; }
            G.ref = dict; G.pmin = G.pmax = 1.0;
            for (int n = 0; n < tours; n++) {
                auto t0 = chrono::steady_clock::now(); long f0 = G.fbs;
                auto sol = G.tour(); int f = G.fbs - f0;
                double s = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
                printf("%s %s %zu %d %.4f\n", p.id.c_str(), name.c_str(), sol.size() + (FAIL - 1) * f, f, s);
            }
            fflush(stdout);
        };
        arm("ctrl", orig);
        for (int v = 0; v < nv; v++) arm("c1_" + to_string(v), mutateDict(p, orig, 1, rng));
        for (int v = 0; v < nv; v++) arm("c3_" + to_string(v), mutateDict(p, orig, 3, rng));
        for (int v = 0; v < nv; v++) arm("rnd_" + to_string(v), randomDict(p, ref, m, rng));
    }
}
