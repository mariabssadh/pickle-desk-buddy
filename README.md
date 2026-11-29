Say hi to your your new little desktop friend Pickle! 🐸 

![Pickle dancing](pickle-dancing.gif)

What Pickle does
Says hi when your laptop starts or wakes up ("Good morning, sunshine! I missed you!"), then the bubble disappears by itself.
Tap Pickle for a little menu:
Review today's tasks: shows your Todoist tasks for today, you can tap one to tick it off (Pickle cheers and does a flip).
Help with work: type a question and Pickle opens the Claude app with it already typed in.
Tech news: a headline from BBC, The Verge or TechCrunch.
Dances to your music (Spotify or Apple Music), with a different dance for each genre: slow R&B sway, afrobeats groove, salsa twirls, k-pop choreo, rave double-flips, rock kicks, hoedowns and more.
Trips if you swipe your mouse fast across its feet (It's cute, I swear!)
Nudges you with little hops if you've been staring at your desktop for 10 minutes.
Goes home when you need to focus: move your mouse to the bottom-left corner, click bye bye Pickle, and it floats away on a lily pad.

Everything is free and no accounts are needed except an optional (free) Todoist token.

Setup (Mac)
Install Python from python.org (the macOS installer).
In Applications → Python 3.x, double-click Install Certificates.command (lets Pickle fetch the news).
Install the free drawing helper (lets Pickle use see-through Mac windows). In Terminal:
/usr/local/bin/python3 -m pip install pyobjc-framework-Cocoa
Put frog_buddy.py in your Home folder and open it in a text editor. Near the top, change YOUR_NAME = "friend" to your own name.

Start Pickle:
/usr/local/bin/python3 ~/frog_buddy.py

Optional: start Pickle without Terminal
As an app: open Script Editor, paste the line below, then File → Export as an Application named Pickle in your Applications folder.
do shell script "/usr/local/bin/python3 $HOME/frog_buddy.py > /dev/null 2>&1 &"

Every time you log in: System Settings → General → Login Items → + → Pickle.

With a keyboard shortcut: in the Shortcuts app, make a shortcut with Open App → Pickle, then click ⓘ → Add Keyboard Shortcut.
Optional: connect Todoist

Tap Pickle → Review today's tasks → Connect Todoist. Pickle opens your Todoist settings; copy your API token and paste it into the box. The token is saved in a hidden file on your own computer (~/.pickle_todoist_key). It is never stored in the code, and .gitignore keeps it out of GitHub.

Make it yours

All the settings are at the top of frog_buddy.py:

Setting	What it does
BUDDY_NAME	The frog's name
YOUR_NAME	What Pickle calls you
FROG_GREEN, CHEEK_COLOR	Pickle's colours
PIXEL	Size: 3 is small, 4 is bigger
DANCE_TO_MUSIC	False turns dancing off
ARTIST_DANCES	Pick a dance for an artist, e.g. {"Maxwell": "slow"}
DESKTOP_MINUTES	How long before the "back to work?" nudge
How it works (for the curious)
Pickle is drawn as pixel art from rows of letters (each letter is a colour), turned into one small picture per pose. Swapping pictures, instead of moving hundreds of squares, keeps the animation smooth.
On Macs it draws with Apple's own windows (via the free pyobjc helper), which allows a truly see-through background. Without the helper it falls back to Python's built-in Tk.
Song genres come from Apple's free public music catalogue, matched to one of 12 dance styles.
Todoist tasks use Todoist's official API. Claude questions open the Claude app through a link, so there's no API cost.
Privacy
Your Todoist token stays in a hidden file on your computer and is never uploaded.
Pickle doesn't collect or send any data except: news headlines it downloads, song names it looks up for genres, and Todoist requests made with your own token.
A small log (~/pickle_log.txt) helps with troubleshooting and stays on your computer.

Disclaimer: the idea is mine and took a while to perfect, but the readme and code have been created with the help of Claude :)
