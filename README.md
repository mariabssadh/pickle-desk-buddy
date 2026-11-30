Say hi to your new little desktop friend Pickle! 🐸 He works on Mac and Windows.

![Pickle dancing](pickle-dancing.gif)

## What Pickle does
- Says hi when your laptop starts or wakes up
- Dances to your Spotify or Apple Music, with a different dance for each genre (slow R&B sway, afrobeats groove, salsa twirls, k-pop choreo, rock kicks and more). His moves land on the beat and get bigger the louder you play it
- Trips if you swipe your mouse fast across his feet
- Hops around to nudge you if you've been staring at your desktop for 10 minutes
- Hops all over your screen when you step away, then goes back to his corner when you return
- Floats off on a lily pad when you click "bye bye Pickle" in the bottom-left corner

## Tap Pickle for a menu
- **Help with work** to ask Claude a question, get help with a job application, or start a 25-minute focus timer
- **My tasks** to see, tick off or add Todoist tasks (he does a flip when you finish one)
- **Music** to play any song in Spotify, pause or skip
- **More** to catch up on unread emails (Mac only), get tech news or open your favourite links

Tap him again to close the menu, and don't worry, everything is free (the only account you might want is a free Todoist one).

## Setup (Mac)
1. Install Python from python.org (the macOS installer)
2. In Applications → Python 3.x, double-click Install Certificates.command so Pickle can fetch the news
3. Install the free drawing helper in Terminal so Pickle gets a see-through window
   ```
   /usr/local/bin/python3 -m pip install pyobjc-framework-Cocoa
   ```
4. Put frog_buddy.py in your Home folder, open it in a text editor and change YOUR_NAME = "friend" to your name
5. Start Pickle
   ```
   /usr/local/bin/python3 ~/frog_buddy.py
   ```

## Setup (Windows)
1. Install Python from python.org and tick "Add python.exe to PATH" on the first screen
2. Download frog_buddy.py and start_pickle_windows.pyw and keep them together in one folder, like Documents
3. Open frog_buddy.py with Notepad and change YOUR_NAME = "friend" to your name
4. Double-click start_pickle_windows.pyw and Pickle shows up in the bottom-right corner (if Windows shows a blue warning, click More info → Run anyway)
5. **Start with Windows** by pressing Win + R, typing shell:startup and pressing Enter, then putting a shortcut to start_pickle_windows.pyw in that folder
6. **Keyboard shortcut** by right-clicking that shortcut, choosing Properties and pressing a combination like Ctrl + Alt + P in the Shortcut key box

On Windows Pickle dances to Spotify in freestyle, since Windows doesn't share the song's volume or exact beat.

## Optional extras (Mac)
- **Start without Terminal** by opening Script Editor, pasting the line below, then File → Export as an Application named Pickle
  ```
  do shell script "/usr/local/bin/python3 $HOME/frog_buddy.py > /dev/null 2>&1 &"
  ```
- **Start at login** in System Settings → General → Login Items → + → Pickle
- **Keyboard shortcut** in the Shortcuts app with Open App → Pickle, then ⓘ → Add Keyboard Shortcut
- **Emails** by adding your email account to the Mac Mail app. Pickle catches you up on all your accounts, or just one if you set MY_EMAIL, and he only reads unread emails and never deletes or sends anything

## Optional extras (both)
- **Todoist** by tapping Pickle → My tasks → Connect Todoist and pasting your API token. It's saved in a hidden file on your computer and never goes into the code or GitHub

## Make it yours
All the settings are at the top of frog_buddy.py.

| Setting | What it does |
|---|---|
| BUDDY_NAME | The frog's name |
| YOUR_NAME | What Pickle calls you |
| FROG_GREEN, CHEEK_COLOR | Pickle's colours |
| PIXEL | Size (3 is small, 4 is bigger) |
| DANCE_TO_MUSIC | False turns dancing off |
| ARTIST_DANCES | Pick a dance for an artist (there's an example in the file) |
| DESKTOP_MINUTES | How long before the "back to work?" nudge |
| FOCUS_MINUTES | How long a focus session lasts |
| AWAY_MINUTES | How long you're away before he hops around (0 turns it off) |
| MY_EMAIL | Which Mail account to catch you up on (empty means all of them) |
| FAVOURITES | Links or folders for "Open my favourites" |

## How it works
- Pickle is pixel art made from rows of letters, one small picture per pose, which keeps him smooth
- On Macs he uses Apple's own see-through windows, and on Windows one colour is made see-through
- Song genres come from Apple's free music catalogue and tempo from Deezer's, so he dances on the beat
- Claude questions open the Claude app through a link, so there's no API cost

## Privacy
- Your Todoist token and emails stay on your computer
- The only things Pickle looks up online are news headlines, song genres and tempo, and your own Todoist tasks
- A small log (~/pickle_log.txt) helps with troubleshooting and stays on your computer

Disclaimer, the idea is mine and took a while to perfect, but the readme and code were made with the help of Claude :)
