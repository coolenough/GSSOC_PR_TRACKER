# GSSoC 2026 PR Tracker

A fast, accurate point calculator for tracking your GSSoC 2026 contributions in real-time.

**Live Demo:** [gssoc-pr-tracker-flame.vercel.app](https://gssoc-pr-tracker-flame.vercel.app)

---

## What It Does

Simply enter your GitHub username and the tracker will:

✅ Fetch all your merged, GSSoC-approved PRs  
✅ Calculate exact points using the official 2026 formula  
✅ Show a detailed breakdown of points per PR  
✅ Display total score, PR count, and averages  
✅ Apply the first PR bonus automatically  

No complex navigation. No waiting for the official leaderboard. Just instant results.

---

## Scoring System

### Base Formula
```
Score per PR = 50 + (difficulty × quality_multiplier) + type_bonuses
```

- Each PR is capped at **175 points** maximum
- Add **+25 bonus** if you have at least 1 approved PR
- Only **merged PRs** with `gssoc:approved` label count

### Difficulty Levels (Pick ONE)
| Label | Points |
|-------|--------|
| `level:beginner` | 20 pts |
| `level:intermediate` | 35 pts |
| `level:advanced` | 55 pts |
| `level:critical` | 80 pts |
| *No label (default)* | 20 pts |

### Quality Multipliers (Optional)
| Label | Multiplier |
|-------|-----------|
| `quality:clean` | ×1.2 |
| `quality:exceptional` | ×1.5 |
| *No label (default)* | ×1.0 |

### Type Bonuses (Cumulative - All Apply)
| Label | Points |
|-------|--------|
| `type:docs` | +5 pts |
| `type:bug`, `type:feature`, `type:testing`, `type:refactor`, `type:design` | +10 pts each |
| `type:accessibility`, `type:performance`, `type:devops` | +15 pts each |
| `type:security` | +20 pts |
| `type:cloud`, `type:web3`, `type:ml-ai` | +20 pts each |

### Blocking Labels (Score = 0)
These labels disqualify a PR:
- `gssoc:invalid`
- `gssoc:spam`
- `gssoc:ai-slop`

---

## Example Calculation

**PR:** "Optimize database query performance"  
**Labels:** `level:advanced`, `quality:exceptional`, `type:performance`, `type:security`, `gssoc:approved`

```
Base Score:           50
Difficulty:           55 (level:advanced)
Quality Multiplier:   × 1.5 (quality:exceptional)
Type Bonuses:         15 (performance) + 20 (security) = +35

Final Score = 50 + (55 × 1.5) + 35
            = 50 + 82.5 + 35
            = 167.5 points ✓
```

---

## How to Use

### Online (No Installation)
1. Visit [gssoc-pr-tracker-flame.vercel.app](https://gssoc-pr-tracker-flame.vercel.app)
2. Enter your GitHub username
3. Click "Track Live Points"
4. View your score breakdown instantly

### Local Setup

**Requirements:**
- Any modern web browser (Chrome, Firefox, Safari, Edge)
- No backend server needed
- Queries GitHub API directly

**Steps:**
1. Clone or download this repository
   ```bash
   git clone https://github.com/coolenough/GSSOC_PR_TRACKER
   cd GSSOC_PR_TRACKER
   ```

2. Open `index.html` in your browser
   ```bash
   # macOS
   open index.html
   
   # Linux
   xdg-open index.html
   
   # Windows
   start index.html
   ```

3. Or use a local server (recommended)
   ```bash
   # Python 3
   python -m http.server 8000
   
   # Node.js (with http-server)
   npx http-server
   
   # Live Server (VS Code extension)
   # Right-click index.html > Open with Live Server
   ```

4. Navigate to `http://localhost:8000` and enter your GitHub username

---

## API Rate Limits

- **Without GitHub Token:** 60 requests/hour
- **With GitHub Token:** 5000 requests/hour

The tracker uses GitHub's public API with anonymous queries. For higher rate limits, you can pass a personal access token by modifying the fetch headers (see code comments).

---

## Features

### Dashboard Metrics
- **Total Points** - Your cumulative score
- **Approved PRs** - Count of merged, valid PRs
- **Avg Points/PR** - Average score per contribution
- **First PR Bonus** - Status of the 25-point bonus

### Detailed PR Table
Each row shows:
- PR title with clickable link to GitHub
- All applied labels with color coding
- Merge date
- Calculated points for that PR

### Real-Time Calculation
- Instant calculations as you type
- No server-side processing (all client-side)
- Transparent point breakdown

---

## Fixed Calculation Issues

This tracker implements the **official GSSOC 2026 scoring formula** with corrections:

✅ Correct difficulty point values (20/35/55/80)  
✅ Proper quality multiplier logic  
✅ Complete type bonus support including security (+20)  
✅ Accurate first PR bonus handling  
✅ Hard cap enforcement at 175 points per PR  

**See `FIXES_SUMMARY.md` for detailed explanation of corrections.**

---

## Tech Stack

- **HTML5** - Semantic structure
- **Tailwind CSS** - Modern, responsive styling
- **Vanilla JavaScript** - Zero dependencies, lightweight
- **GitHub API** - Real-time PR data

**Total Size:** ~15KB (uncompressed)

---

## Troubleshooting

### "Querying GitHub API..." spinner doesn't stop
- Check your internet connection
- Verify the GitHub username is correct (case-sensitive)
- Check browser console (F12) for error messages
- You might have hit the rate limit (60 req/hour without token)

### No PRs appearing
- Make sure your PRs are **merged** (not just open)
- Verify they have the `gssoc:approved` label
- Check they're from an officially registered GSSoC 2026 project
- The PR must have been created after May 1, 2026

### Points seem wrong
- Verify all labels are correct (lowercase, exact match)
- Check for blocking labels (`gssoc:invalid`, `gssoc:spam`, `gssoc:ai-slop`)
- Remember only **merged** PRs count
- Review the `FIXES_SUMMARY.md` for scoring details

---

## Important Notes

### This is NOT the Official Leaderboard
- This is a **community tool** for personal tracking
- Always verify your official score on [gssoc.girlscript.org/leaderboard](https://gssoc.girlscript.org/leaderboard)
- Calculations are filtered to registered GSSoC 2026 projects
- Slight discrepancies may occur due to timing or caching

### Privacy & Data
- No user data is stored
- No authentication required
- All calculations happen in your browser
- GitHub API queries are anonymous

---

## Contributing

Found a bug? Have suggestions? Issues and PRs welcome!

**To report issues:**
1. Check `FIXES_SUMMARY.md` first
2. Open an issue with:
   - Your GitHub username (if comfortable sharing)
   - Expected vs. actual points
   - All labels on your PRs
   - Browser and OS

---

## License

MIT License - See LICENSE file for details

---

## Related Projects

- **[PRODHOSH/gssoc-tracker](https://github.com/PRODHOSH/gssoc-tracker)** - Full-featured tracker with email alerts and analytics (reference implementation)
- **[GSSoC Official Leaderboard](https://gssoc.girlscript.org/leaderboard)** - Official rankings and scores

---

## Support

Need help? 

- **Quick questions:** Check this README
- **Bug reports:** Open a GitHub issue
- **Live chat:** Visit the GSSoC community Discord

---

## Changelog

### v2.0 (Current - Fixed)
- ✅ Fixed difficulty level point values (20/35/55/80)
- ✅ Fixed quality multiplier logic (now uses highest multiplier)
- ✅ Added `level:critical` support (80 pts)
- ✅ Added `type:security` label (20 pts)
- ✅ Corrected `type:devops` to 15 pts
- ✅ Accurate first PR bonus calculation

### v1.0 (Original)
- Basic PR tracker functionality
- GitHub API integration
- Real-time calculations

---

## Built By

**Original:** coolenough  
**Fixes & Improvements:** GSSoC Community  

Made with ❤️ for GSSoC 2026 contributors.

---

**Start tracking now:** [gssoc-pr-tracker-flame.vercel.app](https://gssoc-pr-tracker-flame.vercel.app)
