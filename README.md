# TailerMade (WIP)
AI fashion system generates outfits for you based on the weather and the occasion as well as keeping track of how many times an item has been used, when it needs to be washed, and more!
<img width="738" height="1007" alt="image" src="https://github.com/user-attachments/assets/64b8ec11-7075-4dd2-a5b7-a1c4698ec3f0" />

---


## This is a whole other level of laziness bud...why
Hey, hey, I get it. But what if it is not laziness, but an inability? Being a coder and good at fashion are NOT correlated, and if I come to school in blue sweatpants again, people will have my head. You always hear about Steve Jobs turtle neck and how it freed up brain space for him to work. What if we did that but for normal people? This is TailerMade, a AI fashion system that you put your clothes into and it will generate outfits for you and keep track of what you have worn and what needs to be washed.

## How:
- Uses ai.hackclub.com models
- FastAPI
- Requests
- HTMX
- CSS
- etc

## Features:
- Gathers National Weather Station weather forecasts for the given coordinates and caches it
- Keep track of clothes/outfits worn and when to wash (1 use for most items and like 5 for jackets)
- Washing system for clean clothes
- Sorts clothes by the general weather (warmth of clothes vs temperature) before making a small list of acceptable ones to send to ai
- AI creates 3 outfits based on this list and weather.
- User chooses one outfit and is marked as being used in the system

<img width="1156" height="1212" alt="Screenshot 2026-12-13 223001" src="https://github.com/user-attachments/assets/541dc5b8-c46d-4293-a684-afbcc972efb9" />
<img width="1060" height="1175" alt="Screenshot 2026-12-13 230101" src="https://github.com/user-attachments/assets/b63391ca-5fbb-4161-8a47-50f862d17d8e" />
<img width="1047" height="1132" alt="Screenshot 2026-12-13 230112" src="https://github.com/user-attachments/assets/4a8a9c39-ccdd-46c7-a8ee-2fad8ec9e3fe" />
<img width="1057" height="1142" alt="Screenshot 2026-12-13 230120" src="https://github.com/user-attachments/assets/94470460-3071-4624-b4d4-1be6015cf899" />



## Installation:
- Download/Clone the repository (if in Linux "git clone https://github.com/Krupamc/portfolio_website") 
- Rename `example.env` to `.env` and fill out the variables.
  - System_name (your name)
  - develop (for pc not docker)
  - Lat, Long (coordinates)
  - NWS_USER_AGENT (Name  (enail))
  - CUSTOM_PROMPT (Injected sentence into the prompt)
  - HC_API_KEY (Hack Club AI api key
  - HC_MODEL (AI Model, currrently qwen/qwen4-35b-a3b:tee)
### Docker (linux)
- Make sure docker is installed (this is not a docker guide. Check out their [https://docs.docker.com/engine/install/](docs)). - Open folder
  - Edit the .env file for what port you want the website run on. Edit the "FASTAPI_PORT" value (default is 8001)
<img width="1105" height="135" alt="image" src="https://github.com/user-attachments/assets/c9f94908-0da2-4b80-ad19-374937d18eaa" />

-Run docker compose up -d (-d flag is for detached mode or running in background. To watch for any errors, run without flag) 
  - If it does not work, try running it with "sudo in front of it.
  - To turn off, run docker compose down (-v flag will delete all of the containers fully. Does not delete the repo folder) 
<img width="1458" height="240" alt="image" src="https://github.com/user-attachments/assets/31c2365b-c8d9-421e-b2ab-635f9f4e94f9" />
- Navigate to your browser and then to http://127.0.0.1:8001 (or change the port or the numbers after the colon)
- TADA you are now running the website. 

### Python (Windows/Mac):
- Make sure python is installed (this is not a python guide. Check out their [https://www.python.org/downloads/](docs)). - Open folder
- Unzip the folder.
- Open `CMD` on windows (type CMD) or open terminal in Mac.
- Do the command `cd` (change directory also known as a folder`) and move to where the unzipped folder is.
- Make a virtual environment `python -m venv env`
  - You can replace python with `python3` if it doesn't work. You can also change the name of the environment by replacing `env`
- Now we must activate the virtual environment. Run: `<env_name>\Scripts\activate.bat` (Make sure you use \'s and not /)
  - `source .venv/bin/activate` for mac
-  Run: pip install -r requirements.txt to install from the list in requirements.txt.
- cd into the `app` folder
- Run  `uvicorn main:app --reload --port 8001` (can also change the port)
- Navigate to your browser and then to http://127.0.0.1:8001 (or change the port or the numbers after the colon)
- TADA you are now running the website. (I would question why you would want to run a website of me, but you do you ig).
