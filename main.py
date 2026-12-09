import webbrowser
from urllib.parse import quote

from assistant.voice import speak, listen
from security.privacy_guard import (
    analyze_file,
    show_warning,
    verify_secret_code
)
from database.db_manager import find_contact,log_activity
from pathlib import Path
import os 
import pyautogui
import time

def get_command(prompt=""):
    """Listen for voice; use keyboard if voice is not recognized."""

    if prompt:
        speak(prompt)

    command = listen().strip().lower()

    if command:
        return command

    speak("Sorry Boss, I could not hear you.")
    speak("Please type your command in the terminal.")

    while True:
        command = input("Boss (keyboard): ").strip().lower()

        if command:
            return command

        print("Please type a command.")

def find_file(file_name):
    """Find files using flexible filename matching."""

    home = Path.home()

    search_folders = [
        home / "Desktop",
        home / "OneDrive" / "Desktop",
        home / "Downloads",
        Path(__file__).resolve().parent
    ]

    def normalize(name):
        return "".join(
            ch.lower() for ch in name if ch.isalnum()
        )

    file_name = file_name.strip().strip('"').strip("'")

    requested_name = normalize(file_name)

    # Check full path first
    requested_path = Path(file_name)

    if requested_path.is_file():
        return requested_path

    matches = []

    for folder in search_folders:
        if not folder.is_dir():
            continue

        for candidate in folder.rglob("*"):
            if not candidate.is_file():
                continue

            # Compare both complete filename and filename without extension
            full_name = normalize(candidate.name)
            name_without_extension = normalize(candidate.stem)

            if requested_name in (
                full_name,
                name_without_extension
            ):
                if candidate not in matches:
                    matches.append(candidate)

    if len(matches) == 1:
        print("File found:", matches[0])
        return matches[0]

    elif len(matches) > 1:
        print("Multiple matching files found:")
        for file in matches:
            print(file)

        return None

    print("No matching file found:", file_name)
    return None

def handle_command(command, input_func=None, result_callback = None):
    """Process one command. Return False to stop LEO."""

    if not command:
        return True

    command = command.strip().lower()

    #Stop voice listening
    if command == "stop":
        speak("Okay Boss.")
        return True

    #Exit Leo

    if command in ["exit", "quit", "goodbye", "close leo"]:
        speak("Goodbye Boss. Have a great day.")
        return False

    # YouTube
    elif "youtube" in command:
        if any(word in command for word in
               ["open", "go to", "launch", "start"]):
            speak("Sure Boss. Opening YouTube.")
            webbrowser.open("https://www.youtube.com")
            log_activity("youtube","YouTube","opened")

        else:
            search_text = command.replace("youtube", "").strip()

            if search_text.startswith("search "):
                search_text = search_text[7:].strip()

            if search_text.endswith(" on"):
                search_text = search_text[:-3].strip()

            if search_text:
                speak("Sure Boss. Searching on YouTube.")
                url = (
                    "https://www.youtube.com/results?search_query="
                    + quote(search_text)
                )
                webbrowser.open(url)
                log_activity("Youtube_search",search_text,"search_opened")
            else:
                speak("Opening YouTube.")
                webbrowser.open("https://www.youtube.com")
                log_activity("youtube","YouTube","opened")

    # Instagram
    elif "instagram" in command:
        speak("Sure Boss. Opening Instagram.")
        webbrowser.open("https://www.instagram.com")
        log_activity("instagram", "Instagram","opened")
    
# Analyze / Analyse a file
    elif command.startswith(("analyze ", "analyse ")):
        file_name = command.split(" ", 1)[1].strip()
        file_path = find_file(file_name)

        if file_path is None:
            speak("Sorry Boss, I could not find that file.")
            log_activity(
                "file_analysis", file_name, "file_not_found"
            )

        elif not verify_secret_code(input_func):
            speak("Access denied. Analysis cancelled.")
            log_activity(
                "file_analysis", str(file_path), "access_denied"
            )

        else:
            file_display_name = str(file_path).replace("\\", "/").split("/")[-1]
            speak(f"Analyzing file {file_display_name}.")

            result = analyze_file(str(file_path))
            show_warning(result)

            if result_callback:
                result_callback({
                    "file_name": file_path.name,
                    "findings": result
                })

            log_activity(
                "file_analysis", str(file_path), "analysis_completed"
            )

            speak("File analysis completed.")
        
# Share a file without analyzing its contents
    elif command.startswith("share "):
        print("share branch executed")
        # Read file, recipient and platform from one command
        share_details = command[6:].strip().lower()

        if share_details.endswith(" on whatsapp"):
            platform = "whatsapp"
            share_details = share_details[:-12].strip()

        elif share_details.endswith(" via email"):
            platform = "email"
            share_details = share_details[:-10].strip()

        elif share_details.endswith(" on email"):
            platform = "email"
            share_details = share_details[:-9].strip()

        else:
            speak(
                "Please specify WhatsApp or email in your command."
            )
            return True

        if " to " in share_details:
            file_name, recipient_name = share_details.rsplit(" to ", 1)
            file_name = file_name.strip()
            recipient_name = recipient_name.strip()
        else:
            speak("Please specify the recipient name.")
            return True

        if not file_name or not recipient_name:
            speak("File name or recipient is missing.")
            return True

        # Resolve the file path
        file_path = find_file(file_name)

        if file_path is None:
         speak("Sorry Boss, I could not find that file.")
         log_activity("file_sharing", str(file_name), "file_not_found")

        elif not recipient_name:
            speak("Please say share test PDF to followed by the contact name.")
            log_activity("file_sharing", str(file_path), "contact_name_missing")

        else:
            prompt = "Do you want to prepare this file for sharing? Say yes or no."
            speak(prompt)
            confirmation = (input_func(prompt) if input_func else get_command(prompt))
            confirmation = (confirmation or "").strip().lower()
            

            if confirmation not in [
                "yes", "yes please", "yeah", "yep", "haan", "ha", "han"
            ]:
                speak("File sharing cancelled.")
                log_activity("file_sharing", str(file_path), "cancelled")

            elif not verify_secret_code(input_func):
                speak("Access denied. Sharing cancelled.")
                log_activity("file_sharing", str(file_path), "access_denied")

            else:
                
                if "whatsapp" in platform:
                    speak("Opening WhatsApp Web.")
                    webbrowser.open("https://web.whatsapp.com")

                    speak(
                        "Please wait for WhatsApp Web to load. "
                        "I will try to enter the contact name."
                    )
                    time.sleep(12)

                    print("Recipient:", recipient_name)
                    print("Screen size:", pyautogui.size())

                    # Attempt to focus the WhatsApp search box.
                    # These coordinates depend on your display layout.
                    time.sleep(5)

                    pyautogui.click(403, 206)
                    time.sleep(2)

                    pyautogui.write(recipient_name, interval=0.2)
                    time.sleep(3)

                    print("Search name entered:", recipient_name)

                    # Select the first matching WhatsApp search result
                    pyautogui.press("down")
                    pyautogui.press("enter")
                    time.sleep(3)

                    # Open attachment menu
                    pyautogui.click(717, 969)
                    time.sleep(2)

                    # Select Document
                    pyautogui.click(738, 594)
                    time.sleep(3)

                    # Enter the complete file path
                    #pyautogui.click(919, 1021)
                    pyautogui.write(str(file_path), interval=0.03)
                    pyautogui.press("enter")
                    time.sleep(5)

                    # Ask for final permission
                    speak("Boss, please verify the recipient and attached file.")

                    prompt = "Should I send this file now? Say yes or no."
                    speak(prompt)
                    confirmation = (input_func(prompt) if input_func else get_command(prompt))
                    confirmation = (confirmation or "").strip().lower()

                    yes_answers = [
                       "yes", "yes please", "yeah", "yep",
                       "haan", "han", "ha"
                    ]

                    no_answers = [
                       "no", "no please", "nope",
                        "nah", "nahi", "na"
                    ]

                    if confirmation in yes_answers:
                        speak("Sending your file now.")

                        # Click WhatsApp Send arrow
                        pyautogui.click(1854, 943)
                        time.sleep(3)

                        speak("Send button clicked.")

                        log_activity(
                             "file_sharing",
                            str(file_path),
                             "send_attempted"
                        )

                    elif confirmation in no_answers:
                        speak("Okay Boss. Sharing cancelled.")

                        log_activity(
                            "file_sharing",
                            str(file_path),
                            "cancelled"
                        )

                    else:
                        speak("Confirmation unclear. Sharing cancelled.")

                        log_activity(
                          "file_sharing",
                          str(file_path),
                          "unclear_confirmation"
                        )

                    #time.sleep(2)
                    pyautogui.click(1882,19)
                    time.sleep(3)
                    print("Whatsapp tab closed.")
                elif "gmail" in platform or "email" in platform:
                    speak("Opening Gmail compose window.")
                    webbrowser.open("https://mail.google.com/mail/u/0/#compose")

                    time.sleep(10)
                    time.sleep(10)

                    # Click the Gmail "To" field
                    pyautogui.click(1307, 413)
                    time.sleep(1)

                    pyautogui.write(recipient_name, interval=0.2)
                    time.sleep(3)

                    print("Recipient entered:", recipient_name)
                    # Wait for recipient selection
                    time.sleep(3)

                    # Select recipient suggestion
                    pyautogui.press("enter")
                    time.sleep(2)

                    # Click Gmail attachment icon
                    pyautogui.click(1378, 954)
                    time.sleep(3)

                    # Focus the File name field in Windows dialog
                    pyautogui.hotkey("alt", "n")
                    time.sleep(1)

                    # Enter complete file path
                    pyautogui.write(str(file_path), interval=0.03)
                    pyautogui.press("enter")

                    time.sleep(5)

                    print("Attachment selection attempted:", file_path)

                    speak(
                        "Boss, please verify the recipient name "
                        "and email address before continuing."
                    )

                    # Verify before sending
                    speak(
                     "Boss, please check that the correct recipient "
                     "and file are selected."
                    )

                    prompt = "Should I send this file now? Say yes or no."
                    speak(prompt)
                    confirmation = (input_func(prompt) if input_func else get_command(prompt))
                    confirmation = (confirmation or "").strip().lower()

                    

                    yes_answers = ["yes", "yes please", "yeah", "yep", "haan", "han", "ha"]
                    no_answers = ["no", "no please", "nope", "nah", "nahi", "na"]

                    if confirmation in yes_answers:
                        speak("Sending your file now.")

                        pyautogui.click(1190, 942)
                        time.sleep(3)

                        pyautogui.press("enter")
                        time.sleep(3)

                        speak("Boss, I have accepted Gmail's send confirmation.")
                        log_activity(
                             "file_sharing",
                             str(file_path),
                             "send_button_clicked"
                        )

                    elif confirmation in no_answers:
                        speak("Okay Boss. File sharing cancelled.")

                        log_activity(
                            "file_sharing",
                             str(file_path),
                            "cancelled"
                        )

                    else:
                        speak("I could not understand your confirmation. Sharing cancelled.")
                        log_activity("file_sharing",str(file_path),"unclear_confirmation")
    

                        log_activity(
                            "file_sharing", str(file_path), "gmail_recipient_search_attempted"
                        )
                        #close gmail browser tab
                        #time.sleep(2)
                    pyautogui.click(1882,19)
                    time.sleep(3)
                    print("Gmail tab closed.")
                else:
                    speak("Platform not recognized. Sharing cancelled.")
                    log_activity(
                        "file_sharing", str(file_path), "platform_not_recognized"
                    )
                   
    # WhatsApp
    elif "whatsapp" in command:
        speak("Sure Boss. Opening WhatsApp.")
        webbrowser.open("https://web.whatsapp.com")

    # GitHub
    elif "github" in command:
        speak("Sure Boss. Opening GitHub.")
        webbrowser.open("https://github.com")
    
    # Spotify
    elif command.startswith("play "):
        song_name = command[5:].strip()

        if song_name.endswith(" on spotify"):
            song_name = song_name[:-11].strip()

        if not song_name:
            speak("Please tell me the song name.")
            return True

        speak(f"Searching {song_name} on Spotify.")

        # Open or bring Spotify Desktop App forward
        os.startfile("spotify:")
        time.sleep(8)

        # Search song
        pyautogui.hotkey("ctrl", "l")
        time.sleep(1)

        pyautogui.write(song_name, interval=0.1)
        pyautogui.press("enter")
        time.sleep(5)

        # Click first song's Play button
        pyautogui.click(1034, 466)
        time.sleep(2)

        speak("Playing your song.")
        log_activity("spotify",
            song_name,
            "play_command_executed")
    # Google
    elif "google" in command:
        if any(word in command for word in
               ["open", "go to", "launch", "start"]):
            speak("Sure Boss. Opening Google.")
            webbrowser.open("https://www.google.com")
        else:
            search_text = command.replace("google", "").strip()

            if search_text.startswith("search "):
                search_text = search_text[7:].strip()

            if search_text.endswith(" on"):
                search_text = search_text[:-3].strip()

            if search_text:
                speak("Sure Boss. Searching on Google.")
                url = (
                    "https://www.google.com/search?q="
                    + quote(search_text)
                )
                webbrowser.open(url)
            else:
                speak("Opening Google.")
                webbrowser.open("https://www.google.com")

    # File Explorer
    elif "open files" in command or "open file explorer" in command:
        speak("Sure Boss. Opening File Explorer.")
        webbrowser.open("file:///C:/")

    elif "open desktop" in command:
        speak("Sure Boss. Opening Desktop.")
        webbrowser.open(
            "file:///C:/Users/sneha/Desktop"
        )

    elif "open downloads" in command:
        speak("Sure Boss. Opening Downloads.")
        webbrowser.open(
            "file:///C:/Users/sneha/Downloads"
        )

    # Gmail / Email
    elif "gmail" in command or "email" in command:
        speak("Sure Boss. Opening Gmail.")
        webbrowser.open("https://mail.google.com")

    # LinkedIn
    elif "linkedin" in command:
        speak("Sure Boss. Opening LinkedIn.")
        webbrowser.open("https://www.linkedin.com")

    # ChatGPT
    elif "chatgpt" in command:
        speak("Sure Boss. Opening ChatGPT.")
        webbrowser.open("https://chatgpt.com")

    # Find a contact for a PDF
    elif "send this pdf to" in command:
        recipient_name = command.rsplit(" to ", 1)[-1].strip(
            " .,!?"
        )

        print("Searching contact:", recipient_name)
        contacts = find_contact(recipient_name)

        if len(contacts) == 1:
            contact_name, email_address = contacts[0]
            print("Contact found:", contact_name)
            print("Email address:", email_address)

            speak(f"I found {contact_name} in your contacts.")
            speak("Please check the terminal for the email address.")

        elif len(contacts) > 1:
            speak("Multiple contacts found. Please use the full name.")
            for contact_name, email_address in contacts:
                print(contact_name, "-", email_address)

        else:
            speak("Sorry, I could not find this contact.")

    else:
        speak("Sorry Boss. I don't understand this command yet.")

    return True

def main():
    print("LEO is starting...")

    speak("Hello Boss.")
    speak("LEO is online.")
    speak("You can use voice or keyboard commands.")

    print("\nLEO is running. Say or type 'stop' to exit.\n")

    try:
        while True:
            command = get_command()

            if command in ["stop", "exit", "quit"]:
                speak("Goodbye Boss.")
                print("LEO stopped.")
                break

            should_continue = handle_command(command)

            if should_continue is False:
                break

    except KeyboardInterrupt:
        print("\nLEO stopped by keyboard.")
        speak("Goodbye Boss.")

    finally:
        print("LEO has stopped.")


if __name__ == "__main__":
    main()


