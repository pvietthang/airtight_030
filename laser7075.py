from tkinter import *
from tkinter import ttk,messagebox
from tkinter import font as tkFont
import serial
import serial.tools.list_ports
import datetime
# import pyodbc
from PIL import ImageTk,Image,ImageFont
from pyModbusTCP.client import ModbusClient
from ERROR import *
import traceback
import numpy as np
from threading import Thread
import time
import pandas as pd
import pyautogui as py
import pyperclip
import sqlite3
import snap7
from snap7.util import get_bool, get_int
def save_data(product,DMC,time_start,time_leak,time_laser,rskhi,dmc_ori,result,dmc_scan,status):
    try:
        conn = sqlite3.connect('data.db')
        cursor = conn.cursor()
        # Lưu vào bảng Laser_Original
        # cursor.execute("""
        #     INSERT INTO Laser_Original (
        #         Machine, TimeSave, DMC_Scan, DMC_Internal, DMC_Original, Result, Status
        #     ) VALUES (?, ?, ?, ?, ?, ?, ?)
        # """, (
        #     "Airtight-Leak1",  # Machine
        #     time_laser,  # TimeSave
        #     dmc_scan,    # DMC_Scan
        #     DMC,         # DMC_Internal
        #     dmc_ori,     # DMC_Original
        #     result,      # Result
        #     status       # Status
        # ))
        cursor.execute("""
            INSERT INTO AirLeakage (
                Machine, TimeSave, DMC_Scan, DMC_Internal, DMC_Original, Result, Status, LeakStart, LeakEnd, Leak_Value
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Airtight-Leak1",  # Machine
            time_laser,  # TimeSave
            dmc_scan,    # DMC_Scan
            DMC,         # DMC_Internal
            dmc_ori,     # DMC_Original
            result,      # Result
            status,      # Status
            time_start,   # LeakStart
            time_leak,  # LeakEnd
            rskhi        # Leak_Value
        ))
        if result == 'OK':
            cursor.execute("UPDATE Serial_laser SET Serial = Serial+1")
        # cursor.execute("""
        #     INSERT INTO air_tight (
        #         Machine, Product_type, Barcode, Air_value, Time_Start, Time_Finish, Quality, Note
        #     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        # """, (
        #     "Airtight-Leak1",                # Machine
        #     product,                   # Product_type
        #     DMC,                       # Barcode
        #     rskhi if rskhi else "",    # Air_value
        #     str(time_start)[:-3] if time_start else "",   # Time_Start
        #     str(time_leak)[:-3] if time_leak else "",     # Time_Finish
        #     result,                    # Quality
        #     ""                         # Note
        # ))

        conn.commit()
        return {'status': True, 'message': 'Lưu dữ liệu thành công'}
    except Exception as e:
        print("Lỗi khi lưu dữ liệu vào SQLite:", e)
        return {'status': False, 'message': str(e)}
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
def count():
    try:
        conn = sqlite3.connect('data.db')
        cursor = conn.cursor()
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        # Đếm số lượng OK trong ngày
        cursor.execute("""
            SELECT COUNT(*) FROM AirLeakage
            WHERE DATE(TimeSave) = ? AND Result = 'OK'
        """, (today,))
        ok_count = cursor.fetchone()[0]
        # Đếm số lượng NG trong ngày
        cursor.execute("""
            SELECT COUNT(*) FROM AirLeakage
            WHERE DATE(TimeSave) = ? AND Result = 'NG'
        """, (today,))
        ng_count = cursor.fetchone()[0]
        return {
            'status':True,
            'data':{
                'OK': ok_count, 'NG': ng_count}
            }
            
    except Exception as e:
        print("Lỗi khi đếm dữ liệu:", e)
        return {'status':False, 'error': str(e)}
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
def top10():
    try:
        conn = sqlite3.connect('data.db')
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM AirLeakage
            ORDER BY id DESC
            LIMIT 10
        """)
        rows = cursor.fetchall()
        # Lấy tên cột
        col_names = [description[0] for description in cursor.description]
        data = []
        for row in rows:
            data.append(dict(zip(col_names, row)))
        return {'status': True, 'data': data}
    except Exception as e:
        print("Lỗi khi lấy top 10 dữ liệu từ bảng airtight:", e)
        return {'status': False, 'message': str(e)}
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

py.FAILSAFE = False
def M(adr):
    return adr+8192
appon = True
allow_start  = False
allow_laser = False
result = None
laser_done = False
send_rs_laser = None
bypass_leak = False
time_leak = None
marking = False
time_laser = None
rskhi = None
isWorking = False
reset_label = False
def reset_all():
    global result, allow_start, allow_laser,laser_done,send_rs_laser,bypass_leak,DMC,rskhi,reset_label, marking, time_leak, time_laser
    allow_start  = False
    allow_laser = False
    result = None
    laser_done = False
    send_rs_laser = None
    bypass_leak = False
    time_leak = None
    marking = False
    time_laser = None
    rskhi = None
    DMC = None
    reset_label = True
    
        
def Machine1():
    global result, allow_start, connect1, rskhi, allow_laser, laser_done, send_rs_laser, bypass_leak, laser_test

    PLC_IP = '192.168.3.210'  # S7-1200 PLC IP
    RACK = 0
    SLOT = 1
    DB_NUMBER = 1   # Số DB cần đọc (sửa lại DB_NUMBER nếu khác)
    START_ADDRESS = 0  # Địa chỉ byte bắt đầu đọc (sửa lại nếu khác)
    SIZE = 8  # Số byte cần đọc tuỳ vào số lượng tín hiệu, ví dụ 8 byte (đọc 8 DB bytes)
    
    c1 = snap7.client.Client()
    while appon:
        try:
            if not c1.get_connected():
                print('notok')
                errorlbl.config(text="PLC Disconnected", bg='#f00')
                connect1 = False
                try:
                    c1.connect(PLC_IP, RACK, SLOT)
                    if c1.get_connected():
                        errorlbl.config(text="PLC Connected", bg='#0f0')
                except Exception as e:
                    print(f"Không thể kết nối PLC S7-1200: {e}")
                    time.sleep(1)
                    continue
            # Đọc DB (sửa lại DB và size tuỳ cấu trúc PLC của bạn)
            data = c1.db_read(DB_NUMBER, START_ADDRESS, SIZE)
            # Ví dụ: lấy giá trị bool ở byte 0, bit 0 (DB1.DBX0.0) -> START Button
            allow_start = get_bool(data, 0, 0)
            # Ví dụ: lấy giá trị bool ở byte 0, bit 1 (DB1.DBX0.1) -> cho phép laser
            allow_laser = get_bool(data, 0, 1)
            # Ví dụ: lấy giá trị bool ở byte 0, bit 2 -> laser_done
            laser_done = get_bool(data, 0, 2)
            # Ví dụ: đọc giá trị rskhi (giả sử dạng integer, tại byte 2,3)
            rskhi = get_int(data, 2)
            # Ví dụ:...
            connect1 = True

            time.sleep(0.05)
        except Exception as e:
            print(f"Lỗi đọc S7-1200: {e}")
            connect1 = False
            time.sleep(1)
    try:
        c1.disconnect()
    except:
        pass

DMC=None
def confirm():
    global ready_flag, const_Athresh, const_Bthresh, const_Amin, const_Amax, const_Bmin, const_Bmax, A_title, B_title, config_file
    if not scan_flag:
        messagebox.showerror("Lỗi", "Chưa chọn thiết bị tay scan")
    elif not meter_flag:
        messagebox.showerror("Lỗi", "Chưa chọn thiết bị do")
    else:
        selectcom.destroy()
        ready_flag = True


def selectscan(i):
    global scan_ser, scan_flag
    port = CB_scan.get().split("(")[1].split(")")[0]
    try:
        scan_ser.close()
    except:
        pass
    try:
        scan_ser = serial.Serial(
            port=port,
            baudrate=9600,
            timeout=1,
            parity=serial.PARITY_ODD,
            stopbits=serial.STOPBITS_TWO,
            bytesize=serial.SEVENBITS
        )
        scan_ser.isOpen()
        scan_flag = True
    except:
        scan_flag = False
        messagebox.showerror(
            "Lỗi serial", "Không thể kết nối thiết bị tay quét")


def selectmeter(i):
    global leak_ser, meter_flag
    port = CB_meter.get().split("(")[1].split(")")[0]

    try:
        leak_ser.close()
    except:
        pass
    try:
        leak_ser = serial.Serial(
            port=port,
            baudrate=9600,
            timeout=1,
            parity=serial.PARITY_EVEN,
            stopbits=serial.STOPBITS_TWO,
            bytesize=serial.SEVENBITS
        )
        leak_ser.isOpen()
        meter_flag = True
    except Exception as e:
        print(e)
        meter_flag = False
        messagebox.showerror("Lỗi serial", "Không thể kết nối thiết bị đo")
ports = serial.tools.list_ports.comports()
list_port = []
for port, desc, hwid in sorted(ports):
    # list_port.append("{}: {}".format(port, desc))
    list_port.append(desc)
selectcom = Tk()
selectcom.geometry("500x150+50+50")
selectcom.resizable(False,False)
LB_scan = Label(selectcom, text="USB Serial Device:", font=10, anchor=W)
LB_scan.place(x=10, y=10, height=30, width=200)
CB_scan = ttk.Combobox(selectcom, state="readonly", values=list_port, font=8)
CB_scan.bind("<<ComboboxSelected>>", selectscan)
CB_scan.place(x=210, y=10, height=30, width=280)
LB_meter = Label(selectcom, text="USB Leak Port:", font=10, anchor=W)
LB_meter.place(x=10, y=45, height=30, width=200)
CB_meter = ttk.Combobox(selectcom, state="readonly", values=list_port, font=8)
CB_meter.bind("<<ComboboxSelected>>", selectmeter)
CB_meter.place(x=210, y=45, height=30, width=280)
Btn_COM = Button(selectcom, text="Connect", command=confirm, font=10)
Btn_COM.place(x=390, y=80, height=40, width=100)
selectcom.mainloop()
# if not ready_flag:
#     exit()
def savedata(rslaser,dmc_scan,status):
    global DMC,time_start,time_leak,rskhi,time_laser,dmc_ori,send_rs_laser
    if 'C-VC-GB' in DMC:
        time_leak=datetime.datetime.now()
        time_laser=datetime.datetime.now()
        dmc_ori = DMC
    try:
        ret = save_data('A2312027',DMC,time_start,time_leak,time_laser,rskhi,dmc_ori,rslaser,dmc_scan,status)
    except Exception as e:
        ret = {
            'status':False,
            'message':str(e)
        }
    if not ret['status']:
        messagebox.showerror('Lỗi',ret['message'])
    DMC = None
    time_start = None
    time_leak = None
    time_laser = None
    rskhi = None
    dmc_ori = None
    send_rs_laser = rslaser
    errorlbl.config(text="",bg='#fff')
    cv3_barcode1.config(text='')
first_piece = True
save_flag = False
dmc_ori=None
def read_scanner():
    global DMC,allow_start,time_start,save_flag,dmc_ori
    try:
        if not scan_ser.is_open:
            scan_ser.open()
            errorlbl.config(bg='#0f0',text="Scanner Connected")
        bytesToRead = scan_ser.inWaiting()
        
        data = scan_ser.read(bytesToRead)
        # print(data)
        if len(data) > 0:
            print(data)
            if not laser_test:
                messagebox.showerror("Error","Turn on laser mode")
            elif DMC == None:
                if data.decode().strip() == 'C-VC-GB130-1' or data.decode().strip()=='C-VC-GB129-1':
                    DMC = data.decode().strip()
                    cv3_barcode1.config(text=DMC)
                    time_start = datetime.datetime.now()
                    allow_start = True
                else:
                    dmc_ori = createoriginal(data.decode().strip())
                    # if len(data.decode().strip()) != 27:
                        # messagebox.showerror('Lỗi','Mã không đúng số lượng')
                    if not dmc_ori:
                        messagebox.showerror('Lỗi','Mã không tồn tại')
                    else:
                        DMC = data.decode().strip()
                        cv3_barcode1.config(text=DMC)
                        time_start = datetime.datetime.now()
                        allow_start = True
            else:
                if save_flag:
                    dmc_scan = data.decode().strip()
                    if dmc_ori == dmc_scan:
                        savedata('OK',dmc_scan,'')
                    
                    else:
                        if messagebox.askretrycancel('Lỗi','Mã không khớp, thử lại?'):
                            window.after(1000,read_scanner)
                            return
                        savedata('NG',dmc_scan,'Mã không khớp')
                    save_flag = False
                elif messagebox.askyesno('Cảnh báo','Xác nhận đổi mã DMC'):
                    if data.decode().strip() == 'C-VC-GB130-1' or data.decode().strip()=='C-VC-GB129-1':
                        DMC = data.decode().strip()
                        cv3_barcode1.config(text=DMC)
                        time_start = datetime.datetime.now()
                        allow_start = True
                    else:
                        # if len(data.decode().strip()) != 27:
                            # messagebox.showerror('Lỗi','Mã không đúng số lượng')
                        if not dmc_ori:
                            messagebox.showerror('Lỗi','Mã không tồn tại')
                        else:
                            DMC = data.decode().strip()
                            cv3_barcode1.config(text=DMC)
                            time_start = datetime.datetime.now()
                            allow_start = True
    except Exception as e:
        Systemp_log(traceback.format_exc()).append_new_line()
        try:
            scan_ser.close()
        except:
            pass
        errorlbl.config(bg='#f00',text=str(e))
        # messagebox.showinfo("Lỗi",e)
    window.after(1000,read_scanner)

def read_leak():
    global DMC,allow_start,time_start,save_flag,dmc_ori,rskhi
    try:
        if not leak_ser.is_open:
            leak_ser.open()
            errorlbl.config(bg='#0f0',text="Leakage Connected")
        bytesToRead = leak_ser.inWaiting()
        data = leak_ser.read(bytesToRead)
        if len(data) > 0:
            print(data)
            # if DMC != None:
            rskhi = data.decode().strip().split(':')[-1].split('Pa')[0].strip()
            print(rskhi)
    except Exception as e:
        Systemp_log(traceback.format_exc()).append_new_line()
        try:
            leak_ser.close()
        except:
            pass
        errorlbl.config(bg='#f00',text=str(e))
        # messagebox.showinfo("Lỗi",e)
    window.after(1000,read_leak)


def calibPos(): # chỉnh sửa vị trí click
    def savePos(): # lưu vị trí sau khi chỉnh sửa
        try:
            global  click_pos
            list_pos.to_csv('click_position.csv')
            click_pos = pd.read_csv('click_position.csv', index_col=0)
            tk_calib.destroy()
            tk_calib.quit()
        except:
            Systemp_log(traceback.format_exc()).append_new_line()
    def curPos():
        while True:
            try:
                x,y = py.position()
                time.sleep(1)
                if (x,y) == py.position():
                    list_pos.loc[CB_list_pos.get(),'X'] = x
                    list_pos.loc[CB_list_pos.get(),'Y'] = y
                    break
            except:
                Systemp_log(traceback.format_exc()).append_new_line()
    try:
        list_pos = pd.read_csv('click_position.csv',index_col=0)
        tk_calib = Toplevel(window)
        tk_calib.attributes('-topmost',True)
        tk_calib.geometry("120x180")
        tk_calib.grab_set()
        tk_calib.resizable(False,False)
        
        CB_list_pos = ttk.Combobox(tk_calib,state='readonly',font=font_size,values=pd.read_csv('click_position.csv',index_col=0).index.to_list()[1:])
        CB_list_pos.place(x=5,y=5,width=100,height=30)
        # CB_list_pos.bind("<<ComboBoxSelected>>",curPos)
        btn2 = Button(tk_calib,text="Change",command=curPos,activebackground="red").place(x=5,y=40,width=100,height=30)
        btn5 = Button(tk_calib,text="Save",command=savePos).place(x=5,y=145,width=100,height=30)
        tk_calib.mainloop()
    except:
        Systemp_log(traceback.format_exc()).append_new_line()
def check_duplicate(dmc):
    try:
        return True
        req = requests.get(url=f'{base_url}/manual_scan/check_duplicate/'+dmc)
        data = req.json()
        return data['status']
    except Exception as e:
        print(e)
        return False
def createoriginal(dmc):
    lbtime = datetime.datetime.now().strftime('%y%j')
    cursor.execute("SELECT id, Serial, Time_reset FROM Serial_laser ORDER BY id ASC LIMIT 1")
    row = cursor.fetchone()
    serial_id, serial_val, time_reset = row
    if int(time_reset) < int(lbtime):
        cursor.execute("UPDATE Serial_laser SET Time_reset = ?, Serial = 1 WHERE id = ?", (lbtime, serial_id))
        conn.commit()
        stt_int = 1
    else:
        stt_int = serial_val
    stt = f"{stt_int:03d}"
    if not check_duplicate(lbtime+stt):
        messagebox.showerror('Lỗi','Mã da ton tai '+lbtime+stt)
        return False
    print(dmc[11:19]+'_______'+lbtime+stt)
    return dmc[11:19]+'_______'+lbtime+stt
def read_meter():
    global DMC,save_flag,time_leak,allow_laser,marking,dmc_ori
    try:
        if DMC != None:
            if allow_laser and not marking:
                dmc_ori = dmc_ori.replace('_______',f"{int(rskhi):+07d}")
                print(dmc_ori)
                allow_laser = False
                marking = True
                pyperclip.copy(dmc_ori)
                print('aaaaaa',dmc_ori)
                click_pos = pd.read_csv('click_position.csv',index_col=0)
                py.click(int(click_pos.loc['LaserApp','X']),int(click_pos.loc['LaserApp','Y']))
                time.sleep(0.5)
                py.click(int(click_pos.loc['Text','X']),int(click_pos.loc['Text','Y']))
                time.sleep(0.5)
                py.rightClick(int(click_pos.loc['Text','X']),int(click_pos.loc['Text','Y']))
                time.sleep(0.3)
                py.press('a')
                # py.doubleClick(int(click_pos.loc['Text','X']),int(click_pos.loc['Text','Y']))
                # py.move(70,140)
                # time.sleep(0.3)
                # py.press('a')
                time.sleep(0.3)
                py.hotkey('ctrl','v')
                time.sleep(0.3)
                py.click(int(click_pos.loc['Apply','X']),int(click_pos.loc['Apply','Y']))
                time.sleep(0.3) 
                py.press('f2')
                time.sleep(0.1)
                pyperclip.copy('')
            if time_leak ==None and time_laser != None:
                if result == 'OK':
                    lb_rs[0].config(text=str(rskhi))
                    lb_rs[0].config(bg='#00ff00')
                    save_flag=True
                    time_leak = datetime.datetime.now()
                    # print(calculate_cpk_ppk(20, 15, listdata(i)+[float(rs[i])]))
                elif result == 'NG':
                    lb_rs[0].config(text=str(rskhi))
                    lb_rs[0].config(bg='#00ff00')
                    save_flag=True
                    time_leak = datetime.datetime.now()
            if bypass_leak  and time_laser != None:
                save_flag=True
                        

    except Exception as e:
        Systemp_log(traceback.format_exc()).append_new_line()
        errorlbl.config(text=str(e))
    window.after(1000,read_meter)
ttf_path = "static/Inter-Bold.ttf"
font_size = 20
custom_font = ImageFont.truetype(ttf_path, font_size)
def crfont(size):
    return tkFont.Font(family=custom_font.getname()[0], size=size, weight="bold")
# conn1 = pyodbc.connect('Driver={SQL Server}; Server=192.168.8.57; uid=sa; pwd=1234;Database=GC; Trusted_Connection=No;',timeout=1)
def showtime():
    global cir_show
    try:
        lab_time.config(text=datetime.datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),font=tkFont.Font(family=ImageFont.truetype("static/Inter-ExtraLight.ttf", 15).getname()[0], size=15),bg='#F5F5F5')
        
        try:
            ret = count()
            # print(ret)
        except:
            ret = {
                'status':False
            }
        print(ret)
        if ret['status']:
            try:
                ok_count = ret['data']['OK']
            except:
                ok_count = 0
            try:
                ng_count = ret['data']['NG']
            except:
                ng_count = 0
            qty_lbl.config(text=str(ok_count))
            qty_lbl_ng.config(text=str(ng_count))
    except:
        pass
    lab_time.after(1000,showtime)

def align_top_center(window, width, height):
    # screen_width = window.winfo_screenwidth()
    # screen_height = window.winfo_screenheight()
    x = -8
    y = 0
    window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
ports = serial.tools.list_ports.comports()
list_port = []
# for port, desc, hwid in sorted(ports):
    # list_port.append("{}: {}".format(port, desc))
    # if 'USB' in desc:
# selectscan('COM6')
# # if 'USB' in desc:
# selectleak('COM3')
window = Tk()
window.title('Air Leakage Test - Laser Station')
align_top_center(window, 1920, 1010)
window.config(bg='#F5F5F5')
window.resizable(False,False)
main_menu = Menu(window)
window.configure(menu=main_menu)

edit_menu = Menu(main_menu, tearoff=0)
main_menu.add_cascade(label="Chỉnh Sửa", menu=edit_menu)
edit_menu.add_command(label="Vị Trí Nhấn", command=calibPos)


labeltitle = Label(window,text="Air Leakage Test - Laser Station",font=crfont(30),fg='#000000',anchor=W,bg='#F5F5F5')
labeltitle.place(x=720,y=15)

img_logo = Canvas(window,width=210,height=65,bg='#F5F5F5', highlightthickness=0)
img_logo.place(x=20,y=5)
img1 = ImageTk.PhotoImage(Image.open('Logo.png'))
img_logo.create_image(105,30,image=img1)

img_clock= Canvas(window,width=21,height=21,bg='#F5F5F5', highlightthickness=0)
img_clock.place(x=1680,y=35)
img2 = ImageTk.PhotoImage(Image.open('Clock.png'),size=(20,20))
img_clock.create_image(10,10,image=img2)

lab_time = Label(window, text=datetime.datetime.now(),font=("bold"))
lab_time.place(x=1710,y=30)


fr_quantity = Frame(window,width=930,height=200,bg='#FFFFFF', highlightthickness=0)
fr_quantity.place(x=970,y=80)
qty = Label(fr_quantity,text="Quantity_OK:",font=crfont(18),fg='#000000',anchor=W,bg='#FFFFFF')
qty.place(x=180,y=20) 
qtyNG = Label(fr_quantity,text="Quantity_NG:",font=crfont(18),fg='#000000',anchor=W,bg='#FFFFFF')
qtyNG.place(x=500,y=20) 
qty_lbl = Label(fr_quantity,text="0",font=crfont(25),fg='#006600',anchor=W,bg='#FFFFFF')
qty_lbl.place(x=345,y=13)    
qty_lbl_ng = Label(fr_quantity,text="0",font=crfont(25),fg='#FF0000',anchor=W,bg='#FFFFFF')
qty_lbl_ng.place(x=665,y=13)   


cv_barcode = Canvas(fr_quantity,bg='#EFFBFF', highlightthickness=0)
cv_barcode.place(x=30,y=80,width=820,height=60) 
barcodelbl = Label(fr_quantity,text="Barcode:",font=crfont(20),fg='#000000',anchor=W,bg='#EFFBFF')
barcodelbl.place(x=40,y=93) 
cv3_barcode1 = Label(fr_quantity,text='',font=crfont(22),bg='#FFFFFF', highlightthickness=0,anchor=CENTER)
cv3_barcode1.place(x=180,y=90,width=650,height=40)

errorlbl = Label(fr_quantity,text="",font=crfont(20),fg='#000000',anchor=CENTER,bg='#fff')
errorlbl.place(x=30,y=145,width=820,height=40) 

fr_data = Frame(window,width=930,height=480,bg='#fff', highlightthickness=0)
fr_data.place(x=970,y=300)
cv6_lbl = Label(fr_data,text="Data Table of Air Leakage",font=crfont(20),fg='#000000',anchor=CENTER,bg='#FFFFFF')
cv6_lbl.place(x=0,y=10,width=930)
# his = Label(fr_data, text="History",font=crfont(18),fg='#FFFFFF',anchor=CENTER,bg='#00B4E5', highlightbackground="#00B4E5",highlightthickness=1)
# his.place(x=730,y=10, width=160,height= 40)
style = ttk.Style()
style.theme_use('clam')

style.configure('Treeview', rowheight=34)

style.configure("Treeview.Heading", foreground="#ffffff", background="#00B4E5",bordercolor="#ffffff", borderwidth=1)
trv3 = ttk.Treeview(fr_data,  columns=(1,2,3,4,5,6,7), show="headings")

trv3.column(1, anchor=CENTER, width=180)
trv3.column(2, anchor=CENTER, width=180)
trv3.column(3, anchor=CENTER, width=40)
trv3.column(4, anchor=CENTER, width=150)
trv3.column(5, anchor=CENTER, width=150)
trv3.column(6, anchor=CENTER, width=60)
trv3.column(7, anchor=CENTER, width=80)


trv3.heading(1, text="Internal")
trv3.heading(2, text="Original")
trv3.heading(3, text="Air")
trv3.heading(4, text="TimeStart")
trv3.heading(5, text="TimeFinish")
trv3.heading(6, text="Result")
trv3.heading(7, text="Status")


trv3.grid(row=0, column=0,padx=(20, 0), pady=60, sticky="nsew")
trv3.place(x=40, y=60, height=400)




fr_3d = Frame(window,width=930,height=700,bg='#FFFFFF', highlightthickness=0)
fr_3d.place(x=20,y=80)
img_3d = Canvas(fr_3d,width=930,height=700,bg='#FFFFFF', highlightthickness=0)
img_3d.place(x=0,y=0)
# img3d = ImageTk.PhotoImage(Image.open('7075.png'))
# img_3d.create_image(459,350,image=img3d)
img3d = ImageTk.PhotoImage(Image.open('wooshin.png').resize((850,674)))
img_3d.create_image(459,350,image=img3d)

hole_pos = [[350,600],[100,100],[650,140]]
fr_hole = []
lb_nor = []
lb_dev = []
lb_rs = []
for i in range(1):
    fr_hole.append(Frame(fr_3d,bg="#666666"))
    fr_hole[i].place(x=hole_pos[i][0],y=hole_pos[i][1],width=180,height=37)
    # lb_nor.append(Label(fr_hole[i], text="", bg="#fff",font=crfont(22)))
    # lb_nor[i].place(x=1,y=1,width=89,height=34)
    # lb_dev.append(Label(fr_hole[i], text="", bg="#fff",font=crfont(22)))
    # lb_dev[i].place(x=91,y=1,width=88,height=34)
    lb_rs.append(Label(fr_hole[i], text="", bg="#fff",font=crfont(22)))
    lb_rs[i].place(x=1,y=1,width=178,height=34)
fr_chart = Frame(window,width=1880,height=200,bg='#fff', highlightthickness=0)
fr_chart.place(x=20,y=800)
lb_cpk = Label(fr_chart,text="", anchor='w', justify='left', font=crfont(12),bg='#fff',highlightbackground='#000',highlightthickness=1)
lb_cpk.place(x=5,y=5,width=300,height=190)



# trv.tag_configure('first_row', font=('Arial', 10, 'bold'), background='yellow')


img3 = ImageTk.PhotoImage(Image.open('muiten.png'),size=(20,20))

# read_meter()
read_scanner()
# read_leak()
def update_top10():
    ret = top10()
    if ret['status']:
        for row in trv3.get_children():
            trv3.delete(row)

        for row in ret['data']:
            # print(ret['data'])
            # Xử lý dữ liệu thời gian nếu có
            time_start = str(row.get('LeakStart', ''))[:-4] if row.get('LeakStart') else ''
            time_finish = str(row.get('LeakEnd', ''))[:-4] if row.get('LeakEnd') else ''
            
            trv3.insert('', 'end', values=[
                row.get('DMC_Internal', ''),  # row[1]
                row.get('DMC_Original', ''),      # row[2] 
                row.get('Leak_Value', ''),    # row[3]
                time_start,                  # row[4] - Time_Start
                time_finish,                 # row[5] - Time_Finish  
                row.get('Result', ''),       # row[6] - Result
                row.get('Status', '')       # row[7] - Status
            ])
    lb_cpk.after(1000,update_top10)
# update_top10()
# showtime()
again()
Machine1run = Thread(target=Machine1)
Machine1run.start()
window.mainloop()
appon = False
exit()