import tkinter as tk
from tkcalendar import DateEntry
from datetime import datetime

root = tk.Tk()

root.geometry("300x150")

label = tk.Label(root, text="Chọn ngày khắc:")
label.pack()

date_entry = DateEntry(
    root,
    width=12,
    background="darkblue",
    foreground="white",
    date_pattern="yy/mm/dd"
)

date_entry.pack(pady=10)


def lay_ngay():
    ngay = date_entry.get()

    try:
        # kiểm tra lại format
        date_obj = datetime.strptime(ngay, "%y/%m/%d")
        print("Ngày khắc:", date_obj)

    except ValueError:
        print("Sai định dạng ngày!")


button = tk.Button(root, text="OK", command=lay_ngay)
button.pack()

root.mainloop()
