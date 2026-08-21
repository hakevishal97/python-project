import os
import time
import sys
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
import matplotlib.pyplot as plt
import instaloader
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Global Selenium Driver Variable
active_driver = None


# ---------------------------------------------------------------------------
# 1. Instagram Login (Selenium)
# ---------------------------------------------------------------------------
def instagram_login(username, password):
    global active_driver
    if not username or not password:
        return False, "Username and Password cannot be empty."

    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--disable-notifications")
        options.add_argument("--start-maximized")

        active_driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()), 
            options=options
        )
        active_driver.get("https://www.instagram.com/accounts/login/")

        wait = WebDriverWait(active_driver, 15)
        user_input = wait.until(EC.presence_of_element_located((By.NAME, "username")))
        pass_input = active_driver.find_element(By.NAME, "password")

        user_input.send_keys(username)
        pass_input.send_keys(password)
        pass_input.send_keys(Keys.RETURN)

        time.sleep(5)

        if "login" in active_driver.current_url:
            return False, "Login failed. Check credentials or 2FA."
        
        return True, "Login successful!"

    except Exception as e:
        return False, f"Login Error: {str(e)}"


# ---------------------------------------------------------------------------
# 2. Post Image (Selenium)
# ---------------------------------------------------------------------------
def post_image(image_path, caption):
    global active_driver
    if not active_driver:
        return False, "Please log in first!"

    if not image_path or image_path == "No image selected" or not os.path.exists(image_path):
        return False, "Please select a valid image file."

    try:
        wait = WebDriverWait(active_driver, 10)
        
        create_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//span[text()='Create'] | //*[@aria-label='New post']")))
        create_btn.click()
        time.sleep(2)

        file_input = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@type='file']")))
        file_input.send_keys(os.path.abspath(image_path))
        time.sleep(3)

        next_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[text()='Next']")))
        next_btn.click()
        time.sleep(2)

        next_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[text()='Next']")))
        next_btn.click()
        time.sleep(2)

        if caption:
            caption_area = wait.until(EC.presence_of_element_located((By.XPATH, "//div[@aria-label='Write a caption...']")))
            caption_area.send_keys(caption)
            time.sleep(1)

        share_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[text()='Share']")))
        share_btn.click()
        time.sleep(7)

        return True, "Image posted successfully!"

    except Exception as e:
        return False, f"Post Error: {str(e)}"


# ---------------------------------------------------------------------------
# 3. Download Profile Picture (Instaloader)
# ---------------------------------------------------------------------------
def download_profile_picture(target_username):
    if not target_username:
        return False, "Target username cannot be empty."

    try:
        L = instaloader.Instaloader(
            download_pictures=True, 
            download_videos=False, 
            download_comments=False, 
            save_metadata=False
        )
        L.download_profile(target_username, profile_pic_only=True)
        return True, f"Profile picture downloaded for @{target_username}"
    except Exception as e:
        return False, f"Download Error: {str(e)}"


# ---------------------------------------------------------------------------
# 4. Download Post or Reel (Instaloader)
# ---------------------------------------------------------------------------
def download_post(url_or_shortcode):
    if not url_or_shortcode:
        return False, "URL or Shortcode cannot be empty."

    try:
        if "instagram.com/p/" in url_or_shortcode:
            shortcode = url_or_shortcode.split("instagram.com/p/")[1].split("/")[0]
        elif "instagram.com/reel/" in url_or_shortcode:
            shortcode = url_or_shortcode.split("instagram.com/reel/")[1].split("/")[0]
        else:
            shortcode = url_or_shortcode.strip()

        L = instaloader.Instaloader(
            download_pictures=True, 
            download_videos=True, 
            download_comments=False, 
            save_metadata=False
        )
        post = instaloader.Post.from_shortcode(L.context, shortcode)
        L.download_post(post, target="downloads")
        return True, f"Post/Reel {shortcode} downloaded successfully."
    except Exception as e:
        return False, f"Post Download Error: {str(e)}"


# ---------------------------------------------------------------------------
# 5. Generate Engagement Report (Instaloader + Pandas + Matplotlib)
# ---------------------------------------------------------------------------
def generate_report(target_username, max_posts=10):
    if not target_username:
        return False, "Target username cannot be empty."

    try:
        L = instaloader.Instaloader()
        profile = instaloader.Profile.from_username(L.context, target_username)

        posts_data = []
        count = 0

        for post in profile.get_posts():
            if count >= max_posts:
                break
            posts_data.append({
                "Date": post.date_local,
                "Likes": post.likes,
                "Comments": post.comments
            })
            count += 1

        if not posts_data:
            return False, "No public posts found."

        df = pd.DataFrame(posts_data)

        plt.figure(figsize=(10, 5))
        plt.plot(df["Date"], df["Likes"], marker="o", label="Likes", color="red")
        plt.plot(df["Date"], df["Comments"], marker="s", label="Comments", color="blue")
        plt.title(f"Engagement Report for @{target_username}")
        plt.xlabel("Date")
        plt.ylabel("Count")
        plt.legend()
        plt.grid(True)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()

        return True, f"Report generated for @{target_username} ({count} posts)."
    except Exception as e:
        return False, f"Report Error: {str(e)}"


# ---------------------------------------------------------------------------
# 6. GUI (Tkinter)
# ---------------------------------------------------------------------------
def run_gui():
    root = tk.Tk()
    root.title("Instagram Automation Tool")
    root.geometry("420x580")

    tk.Label(root, text="Instagram Automation Tool", font=("Arial", 14, "bold")).pack(pady=10)
    status_var = tk.StringVar(value="Ready.")

    def set_status(text):
        status_var.set(text)
        root.update_idletasks()

    # --- Login section ---
    tk.Label(root, text="Username").pack()
    username_entry = tk.Entry(root, width=30)
    username_entry.pack()

    tk.Label(root, text="Password").pack()
    password_entry = tk.Entry(root, width=30, show="*")
    password_entry.pack()

    def on_login():
        set_status("Logging in...")
        success, message = instagram_login(username_entry.get().strip(), password_entry.get().strip())
        set_status(message)
        messagebox.showinfo("Login", message) if success else messagebox.showerror("Login", message)

    tk.Button(root, text="Login", width=25, command=on_login).pack(pady=5)

    # --- Post image section ---
    image_path_var = tk.StringVar(value="No image selected")
    caption_entry = tk.Entry(root, width=30)

    def browse_image():
        path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.jpeg *.png")])
        if path:
            image_path_var.set(path)

    def on_post():
        set_status("Preparing post...")
        success, message = post_image(image_path_var.get(), caption_entry.get().strip())
        set_status(message)
        messagebox.showinfo("Post Image", message) if success else messagebox.showerror("Post Image", message)

    tk.Button(root, text="Browse Image", width=25, command=browse_image).pack(pady=(15, 0))
    tk.Label(root, textvariable=image_path_var, fg="gray").pack()
    tk.Label(root, text="Caption").pack()
    caption_entry.pack()
    tk.Button(root, text="Post Image", width=25, command=on_post).pack(pady=5)

    # --- Download profile picture section ---
    pic_username_entry = tk.Entry(root, width=30)

    def on_download_pic():
        set_status("Downloading profile picture...")
        success, message = download_profile_picture(pic_username_entry.get())
        set_status(message)
        messagebox.showinfo("Profile Picture", message) if success else messagebox.showerror("Profile Picture", message)

    tk.Label(root, text="Username (for profile picture)").pack(pady=(15, 0))
    pic_username_entry.pack()
    tk.Button(root, text="Download Profile Picture", width=25, command=on_download_pic).pack(pady=5)

    # --- Download post/reel section ---
    post_url_entry = tk.Entry(root, width=30)

    def on_download_post():
        set_status("Downloading post/reel...")
        success, message = download_post(post_url_entry.get())
        set_status(message)
        messagebox.showinfo("Post/Reel", message) if success else messagebox.showerror("Post/Reel", message)

    tk.Label(root, text="Post/Reel URL or shortcode").pack(pady=(15, 0))
    post_url_entry.pack()
    tk.Button(root, text="Download Post/Reel", width=25, command=on_download_post).pack(pady=5)

    # --- Engagement report section ---
    report_username_entry = tk.Entry(root, width=30)

    def on_report():
        set_status("Generating engagement report...")
        success, message = generate_report(report_username_entry.get())
        set_status(message)
        messagebox.showinfo("Report", message) if success else messagebox.showerror("Report", message)

    tk.Label(root, text="Username (for report)").pack(pady=(15, 0))
    report_username_entry.pack()
    tk.Button(root, text="Generate Engagement Report", width=25, command=on_report).pack(pady=5)

    # --- Status bar and Exit ---
    tk.Label(root, textvariable=status_var, fg="blue", wraplength=380).pack(pady=10)

    def on_exit():
        if active_driver:
            try:
                active_driver.quit()
            except Exception:
                pass
        root.destroy()

    tk.Button(root, text="Exit", width=25, command=on_exit).pack(pady=10)

    print("Opening GUI Window...")
    root.mainloop()


if __name__ == "__main__":
    try:
        run_gui()
    except Exception as err:
        print("An error occurred while launching GUI:")
        traceback.print_exc()
