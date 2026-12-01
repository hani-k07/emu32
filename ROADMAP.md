# emu32 roadmap

- Decide whether to remove the old parser models and bundled legacy source fixtures from the core. The current editor and Examples menu expose only directive-free 16-bit and 32-bit classroom modes; historical core tests still use the older models. See [DECISIONS.md](DECISIONS.md).
- Review process isolation for Unicorn, Keystone, and Capstone before claiming hostile native-code containment. Guest memory protection and instruction budgets do not isolate a native engine crash.
- Verify frozen packages on additional Linux desktops and classroom Windows images, then publish a new release containing the mode selector and Options changes. The retained v0.16.1 ZIP predates them.
- Decide the exact trademark or branding policy with legal review. GPL-2.0-or-later remains the software license; no additional redistribution restriction has been applied.
- Consider a separate design review before changing the established editor/debugger navigation or window structure.
