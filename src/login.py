from database.init_db import Database
import tkinter as tk
from tkinter import messagebox
from src.catalogy import Window


class LoginWindow:
  def __init__(self):
    self.db = Database()
    self.root = tk.Tk()
    self.root.title("Мир мотоциклов — Авторизация")
    self.root.geometry("400x300")
    self.root.resizable(False, False)
    self.create_widgets()
    self.catalog_window = None
  def create_widgets(self):
    self.root_label = tk.Label(self.root, text="MOTO WORLD\nАвторизация", font=("Calibri", 22, 'bold'))
    self.root_label.pack(pady=20)
    self.entry_label = tk.Label(self.root, text="Введите логин")
    self.entry = tk.Entry(self.root)
    self.entry_label.pack()
    self.entry.pack()
    self.password_label = tk.Label(self.root, text="Введите пароль")
    self.password = tk.Entry(self.root, show="*")
    self.password_label.pack()
    self.password.pack()
    self.sing_label = tk.Button(self.root, text="Войти", command=self.login)
    self.sing_label.pack(pady=15)
  def login(self):
    log = self.entry.get()
    pas = self.password.get()
    if not log or not pas:
      messagebox.showerror("Ошибка", "Введите логин и пароль")
      return
    user = self.db.get_user_by_login(log)
    if user:
      if pas == user[6]:
        self.role = user[5]
        self.user_id = user[0]
        if self.catalog_window is None:
          
          self.catalog_window = Window(1000, 700, parent=self.root, login_window=self, user_id=self.user_id, role=self.role)
          self.root.withdraw()
      
      else: 
        messagebox.showerror("Ошибка", "Неверный пароль")
        return
        
    else:
      messagebox.showerror("Ошибка", "Такого пользователя нет")
      return
  def run(self):
    self.root.mainloop()