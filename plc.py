import snap7
from snap7.util import get_bool, get_int
import time
import threading
import datetime
from tkinter import *
from tkinter import ttk,messagebox
from tkinter import font as tkFont
from PIL import ImageTk,Image,ImageFont
from ERROR import *
import traceback
import requests
import env_variable as env
import json
import serial

api_host_url = env.get_env("API_HOST_URL")
sql_host_url = env.get_env("SQL_HOST_URL")
laser_api_host_url = env.get_env("LASER_API_HOST_URL")
leak_com = env.get_env("LEAK_COM")
barcode_com = env.get_env("BARCODE_COM")
scan_ser = None
leak_ser = None
scan_flag = False
meter_flag = False
master_ok_list = [x.strip() for x in (env.get_env('MASTER_OK') or '').split(',') if x.strip()]
master_ng_list = [x.strip() for x in (env.get_env('MASTER_NG') or '').split(',') if x.strip()]
master_mode = None
write_master_plc = False

def check_is_master(barcode):
    if barcode in master_ok_list:
        return "Master OK"
    if barcode in master_ng_list:
        return "Master NG"
    return None


dmc_internal = None
dmc_original = None
request_scan_original = False
nc_id = None
line_no = ''
reset_ui = False
reset_plc = True
app_on = True
ttf_path = "static/Inter-Bold.ttf"
font_size = 20
custom_font = ImageFont.truetype(ttf_path, font_size)
def crfont(size):
    return tkFont.Font(family=custom_font.getname()[0], size=size, weight="bold")
def align_top_center(window, width, height):
    x = -8
    y = 0
    window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
def reset_variable():
    global leak_start_time, nc_start_time, nc_stop_time, han_start_time, han_stop_time,dmc_internal,dmc_original,reset_ui,reset_plc,allow_start,error_log
    global master_mode
    master_mode = None
    reset_plc = True
    reset_ui = True
    allow_start = False
    dmc_internal = None
    dmc_original = None
    leak_start_time = None
    nc_start_time = None
    nc_stop_time = None
    han_start_time = None
    han_stop_time = None
    error_log=None

def save_leak(dmc,result,note,air_leak_value):
    global leak_start_time,leak_id
    try:
        payl = {
            "Machine": "AL_NC_LS_0030",
            "Product_type": "A2410030",
            "Barcode": dmc,
            "Position": "",
            "Air_value": air_leak_value,
            "Time_Start": leak_start_time,
            "Time_Finish": str(datetime.datetime.now())[:-3],
            "Quality": result,
            "Note": note
        }
        ret = requests.post(url=api_host_url+'Airtight/'+'save_leak_data',json=payl)
        if ret.json()['status']:
            leak_id = ret.json()['data']['id']
            leak_start_time = None
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message':e
        }
def update_leak_data(leak_id):
    try:
        payl = {
            'id':leak_id,
            'Barcode':dmc_original
        }
        ret = requests.post(url=api_host_url+'Airtight/'+'update_airtight_dmc',json=payl)
        print(ret.text)
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message':e
        }
def save_nc(dmc,result,note,MotorCurrent,Position,Thrust):
    global nc_start_time,nc_id
    try:
        
        payl = {
          "Machineno": "AL_NC_LS_0030",
          "DMC_product":dmc,
          "MotorCurrent": MotorCurrent,
          "Position": Position,
          "TimeStart": nc_start_time,
          "TimeFinish": str(datetime.datetime.now())[:-3],
          "Result": result,
          "Thrust": Thrust
        }
        ret = requests.post(url=api_host_url+'Airtight/'+'save_dongbin_data',json=payl)
        print(ret.text)
        if ret.json()['status']:
            nc_id = ret.json()['data']['id']
            nc_start_time = None
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message':e
        }
def update_nc_data(nc_id):
    try:
        payl = {
            'id':nc_id,
            'DMC_product':dmc_original
        }
        ret = requests.post(url=api_host_url+'Airtight/'+'update_dongbin_dmc',json=payl)
        print(ret.text)
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message':e
        }
def save_han(dmc_scan,result,note):
    global han_start_time,han_stop_time
    try:
        import requests
        payload = {
            "machine": "AL_NC_LS_0030",
            "DMC": dmc_internal,
            "time_laser": han_stop_time,
            "dmc_ori": dmc_original,
            "dmc_scan": dmc_scan,
            "result": result,
            "status": note
        }
        ret = requests.post(url=api_host_url+'Laser/'+'save_data_laser_original', json=payload)
        print(ret.text)
        r_json = ret.json() if hasattr(ret, 'json') else None
        # Reset times regardless of result
        han_start_time = None
        han_stop_time = None
        return r_json
    except Exception as e:
        return {
            'status': False,
            'message': str(e)
        }
def check_dmc_internal(dmc_internal):
    try:
        payl = {
            'product':'A2410030',
            'DMC':dmc_internal
        }
        ret = requests.post(url=api_host_url+'Airtight/'+'Cross_Check_Data',json=payl)
        print(ret.text)
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message':e
        }

def checkdmc(dmc_internal):
    global line_no
    try:
        url='http://192.168.8.57:5000/api/v1/ng_reports/machining_detail'
        payl={
            "barcode": dmc_internal,
            "op": "OP2"
            }
        # print(payl)
        Req = requests.post(url,json=payl)
        get =  Req.json()
        # print(get)
        return get
    except:
        Systemp_log(traceback.format_exc()).append_new_line()
        return {'status': False, 'message': 'Lỗi kiểm tra dữ liệu gia công'}  

def create_dmc_original(dmc_internal):
    global line_no
    try:
        print("tao dmc orginal")
        with open('serial_no.json', 'r', encoding='utf-8') as f:
            serial_data = json.load(f)
        Mabanve = str(serial_data['A2410030']['Model'])
        PhienBan = str(serial_data['A2410030']['Revision'])
        cncprog = str(serial_data['A2410030']['Program'])

        for _ in range(5):
            if len(line_no) < 3:
                line_no = '0' + line_no
        payl = {
            'product':'A2410030',
            'dmc_internal':dmc_internal,
            'model':Mabanve,
            'revision': PhienBan,
            'line': line_no,
            'program': cncprog
        }
        print(api_host_url+'Airtight/'+'create_dmc_original')
        ret = requests.post(url=api_host_url+'Airtight/'+'create_dmc_original',json=payl)
        print(ret.json())
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message':str(e)
        }
import socket
def send_laser_dmc(dmc):
    try:
        print("send_laser")
        # HOST = laser_api_host_url
        # PORT = 5000
        
        # with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        #     s.connect((HOST, PORT))
        #     s.sendall(f"{dmc}\n".encode())

        #     data = s.recv(1024)
        # print("Response:", data.decode()) 
        print(laser_api_host_url+dmc)
        ret = requests.get(url=laser_api_host_url+dmc)
        print(ret.text)
        return ret.json()
    except Exception as e:
        return {
            'status':False,
            'message': str(e)
        }
reset_variable()
def selectscan():
    global scan_ser, scan_flag
    port = env.get_env('BARCODE_COM')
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

def selectmeter():
    global leak_ser, meter_flag
    port = env.get_env('LEAK_COM')

    try:
        leak_ser.close()
    except:
        pass
    try:
        leak_ser = serial.Serial(
            port=port,
            baudrate=19200,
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

def read_leak():
    global air_leak_value, master_mode
    try:
        if not leak_ser.is_open:
            leak_ser.open()
            errorlbl.config(bg='#0f0',text="Leakage Connected")
        bytesToRead = leak_ser.inWaiting()
        data = leak_ser.read(bytesToRead)
        if len(data) > 0:
            print(data)
            air_leak_value = data.decode().strip().split(',')[3].split('l')[0].strip()
            print(air_leak_value)
            result_air_leak = data.decode().strip().split(',')[1][:2]
            print(result_air_leak)
            note = master_mode if master_mode else ''
            if 'OK' in result_air_leak:
                ret = save_leak(dmc_internal,'OK',note,air_leak_value)
            elif 'NG' in result_air_leak:
                ret = save_leak(dmc_internal,'NG',note,air_leak_value)
            if not ret['status']:
                messagebox.showerror('Error',ret['message'])
            if master_mode:
                reset_variable()
                update_master_ui()

    except Exception as e:
        Systemp_log(traceback.format_exc()).append_new_line()
        try:
            leak_ser.close()
        except:
            pass
        errorlbl.config(bg='#f00',text=str(e))
        # messagebox.showinfo("Lỗi",e)
    window.after(1000,read_leak)

def Machine1():
    global connect1
    global reset_ui
    global leak_start_time, nc_start_time, nc_stop_time, han_start_time, han_stop_time
    global allow_start,request_scan_original,dmc_original,error_log,reset_plc
    global write_master_plc
    PLC_IP = '192.168.66.2'
    RACK = 0
    SLOT = 1
    DB_NUMBER = 6
    START_ADDRESS = 0
    SIZE = 16
    c1 = snap7.client.Client()
    
    while app_on:
        try:
            if not c1.get_connected():
                print('notok')
                connect1 = False
                try:
                    c1.connect(PLC_IP, RACK, SLOT)
                    print('ok')
                except Exception as e:
                    print(f"Không thể kết nối PLC S7-1200: {e}")
                    time.sleep(1)
                    continue
            
            data = c1.db_read(DB_NUMBER, START_ADDRESS, SIZE)
            reset_button = get_bool(data, 6, 0)
            emc_button = get_bool(data, 0, 0)
            by_pass = get_bool(data, 0, 1)
            # Đảo trạng thái của bit 14.0 trong DB6 (DB6.DBX14.0)
            db14_byte = c1.db_read(DB_NUMBER, 14, 1)
            db14_byte = bytearray(db14_byte)
            db14_byte[0] ^= (1 << 0)  # Đảo bit 0
            c1.db_write(DB_NUMBER, 14, db14_byte)
            if by_pass != bypass_enabled:
                # Ghi giá trị bypass_enabled vào bit by_pass (DB6.DBX0.3)
                db0_byte = c1.db_read(DB_NUMBER, 0, 1)
                db0_byte = bytearray(db0_byte)
                if bypass_enabled:
                    db0_byte[0] |= (1 << 1)
                else:
                    db0_byte[0] &= ~(1 << 1)
                c1.db_write(DB_NUMBER, 0, db0_byte)
            if reset_plc:
                zero_data = bytearray(SIZE)
                try:
                    c1.db_write(DB_NUMBER, START_ADDRESS, zero_data)
                    print("Đã ghi các giá trị 0 vào DB")
                except Exception as e:
                    print(f"Lỗi khi ghi 0 vào DB: {e}")
                reset_plc = False
            if reset_button or emc_button:
                reset_variable()
            if write_master_plc:
                try:
                    db60_b = c1.db_read(60, 1, 1)
                    db60_b = bytearray(db60_b)
                    db60_b[0] |= (1 << 0)
                    c1.db_write(60, 1, db60_b)
                    print("Ghi 1 vao DB60.DBX1.0 (Master Mode)")
                except Exception as e:
                    print(f"Lỗi khi ghi DB60.DBX1.0: {e}")
                write_master_plc = False
            if allow_start:
                db2_byte = c1.db_read(DB_NUMBER, 0, 1)
                db2_byte = bytearray(db2_byte)
                db2_byte[0] |= (1 << 2)
                c1.db_write(DB_NUMBER, 0, db2_byte)
                allow_start = False
            leak_start = get_bool(data, 8, 0)
            nc_start = get_bool(data, 10, 0)
            nc_stop = get_bool(data, 10, 1)
            nc_ok = get_bool(data, 10, 2)
            nc_ng = get_bool(data, 10, 3)
            han_start = get_bool(data, 12, 0)
            han_stop = get_bool(data, 12, 1)
            if leak_start:
                if dmc_internal is not None:
                    leak_start_time = str(datetime.datetime.now())[:-3]
                try:
                    db2_byte = c1.db_read(DB_NUMBER, 8, 1)
                    db2_byte = bytearray(db2_byte)
                    db2_byte[0] &= ~(1 << 0)
                    c1.db_write(DB_NUMBER, 8, db2_byte)
                    print("Reset DB2.0 thành công")
                except Exception as e:
                    print(f"Lỗi khi reset DB2.0: {e}")
            if nc_start:
                if dmc_internal is not None:
                    if nc_start_time is None:
                        nc_start_time = str(datetime.datetime.now())[:-3]
                try:
                    db4_byte = c1.db_read(DB_NUMBER, 10, 1)
                    db4_byte = bytearray(db4_byte)
                    db4_byte[0] &= ~(1 << 0)
                    c1.db_write(DB_NUMBER, 10, db4_byte)
                    print("Reset DB4.0 thành công")
                except Exception as e:
                    print(f"Lỗi khi reset DB4.0: {e}")
            # if nc_stop:
            #     if nc_stop_time is not None:
            #         nc_stop_time = datetime.datetime.now()
            #     else:
            #         nc_stop_time = datetime.datetime.now()
            #     print("NC stop",datetime.datetime.now())
            #     try:
            #         db2_byte = c1.db_read(DB_NUMBER, 4, 1)
            #         db2_byte = bytearray(db2_byte)
            #         db2_byte[0] &= ~(1 << 1)
            #         c1.db_write(DB_NUMBER, 4, db2_byte)
            #         print("Reset DB4.1 thành công")
            #     except Exception as e:
            #         print(f"Lỗi khi reset DB4.1: {e}")
            if nc_ok:
                if dmc_internal is not None and nc_start_time is not None:
                    save_nc(dmc_internal,'OK','','','','')
                    ret = create_dmc_original(dmc_internal)
                    if ret['status']:
                        dmc_original = ret['data']['dmc_original']
                        ret = send_laser_dmc(dmc_original)
                        if not ret['status']:
                            error_log = ret['message']
                    else:
                        error_log = ret['message']
                try:
                    db2_byte = c1.db_read(DB_NUMBER, 10, 1)
                    db2_byte = bytearray(db2_byte)
                    db2_byte[0] &= ~(1 << 2)
                    c1.db_write(DB_NUMBER, 10, db2_byte)
                    print("Reset DB4.2 thành công")
                except Exception as e:
                    print(f"Lỗi khi reset DB4.2: {e}")
            # if nc_ng:
            #     if dmc_internal is not None and nc_start_time is not None:
            #         save_nc(dmc_internal,'NG','','','','')
                    
            #     try:
            #         db2_byte = c1.db_read(DB_NUMBER, 4, 1)
            #         db2_byte = bytearray(db2_byte)
            #         db2_byte[0] &= ~(1 << 3)
            #         c1.db_write(DB_NUMBER, 4, db2_byte)
            #         print("Reset DB4.3 thành công")
            #     except Exception as e:
            #         print(f"Lỗi khi reset DB4.3: {e}")
            
            if han_start:
                if dmc_internal is not None:
                    han_start_time = str(datetime.datetime.now())[:-3]
                print("HAN start",datetime.datetime.now())
                try:
                    db6_byte = c1.db_read(DB_NUMBER, 12, 1)
                    db6_byte = bytearray(db6_byte)
                    db6_byte[0] &= ~(1 << 0)
                    c1.db_write(DB_NUMBER, 12, db6_byte)

                    print("Reset DB6.0 thành công")
                except Exception as e:
                    print(f"Lỗi khi reset DB6.0: {e}")
            if han_stop:
                if dmc_internal is not None and han_start_time is not None:
                    han_stop_time = str(datetime.datetime.now())[:-3]
                print("HAN stop",datetime.datetime.now())
                request_scan_original = True
                error_log = "Rescan DMC Original"
                try:
                    db6_byte = c1.db_read(DB_NUMBER, 12, 1)
                    db6_byte = bytearray(db6_byte)
                    db6_byte[0] &= ~(1 << 1)
                    c1.db_write(DB_NUMBER, 12, db6_byte)
                    print("Reset DB6.1 thành công")
                except Exception as e:
                    print(f"Lỗi khi reset DB6.1: {e}")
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
def laser_manual(event=None):
    if dmc_internal is None:
        messagebox.showerror('Error','Vui lòng nhập mã DMC')
        return
    if master_mode:
        messagebox.showwarning('Cảnh báo', 'Đang ở chế độ Master, không thể chạy Laser Manual')
        return
    global dmc_original,error_log
    ret = create_dmc_original(dmc_internal)
    print(ret)
    if ret['status']:
        dmc_original = ret['data']['dmc_original']
        ret = send_laser_dmc(dmc_original)
        if not ret['status']:
            error_log = ret['message']
    else:
        error_log = ret['message']
def show_message_error():
    global error_log
    if error_log != None:
        messagebox.showerror('Error',error_log)
        error_log=None
    window.after(1000,show_message_error)
def read_scanner():
    global dmc_internal,dmc_original,allow_start,scan_ser,request_scan_original,line_no,dateshift
    global master_mode, write_master_plc
    try:
        # Cập nhật giá trị thẻ dán lên label giao diện khi nhận được DMC mới
        cv3_barcode1_internal.config(text=dmc_internal if dmc_internal else "")
        cv3_barcode1_original.config(text=dmc_original if dmc_original else "")
        update_master_ui()
        if not scan_ser.is_open:
            scan_ser.open()
            errorlbl.config(bg='#0f0',text="Scanner Connected")
        bytesToRead = scan_ser.inWaiting()
        
        data = scan_ser.read(bytesToRead)
        barcode = data.decode(errors='ignore').strip()
        if len(barcode) > 0:
            print(data)
            if dmc_internal == None:
                m_mode = check_is_master(barcode)
                if m_mode:
                    dmc_internal = barcode
                    master_mode = m_mode
                    write_master_plc = True
                    allow_start = True
                    update_master_ui()
                    scan_ser.reset_input_buffer()
                    return

                ret = check_dmc_internal(barcode) 
                ret1 = checkdmc(barcode)
                if not ret1.get('status'):   # False hoặc None đều bị bắt
                    scan_ser.reset_input_buffer()  # Xóa sạch dữ liệu còn sót trong cổng COM
                    messagebox.showerror('Lỗi', 'Không có dữ liệu gia công')
                    return
                line_no = ret1["data"]["lineNo"]
                dateshift = ret1["data"]["dateShift"]
                if ret['status'] and ret1['status']:
                    dmc_internal = barcode
                    master_mode = None
                    allow_start = True
                    print(line_no,dateshift)
                else:
                    scan_ser.reset_input_buffer()
                    messagebox.showerror('Error',ret['message'])
                    return
            else:
                if request_scan_original:
                    dmc_scan = barcode
                    if dmc_original == dmc_scan:
                        ret = save_han(dmc_scan, 'OK', '')
                        if not ret['status']:
                            messagebox.showerror('Error', ret['message'])
                        ret_leak = update_leak_data(leak_id)
                        if not ret_leak['status']:
                            messagebox.showerror('Error', ret_leak['message'])
                        ret_nc = update_nc_data(nc_id)
                        if not ret_nc['status']:
                            messagebox.showerror('Error', ret_nc['message'])
                        reset_variable()                    
                    else:
                        if messagebox.askretrycancel('Lỗi','Mã không khớp, thử lại?'):
                            return
                        save_han(dmc_scan,'NG','Mã không khớp')
                    request_scan_original = False
                elif messagebox.askyesno('Cảnh báo','Xác nhận đổi mã DMC'):
                    m_mode = check_is_master(barcode)
                    if m_mode:
                        dmc_internal = barcode
                        master_mode = m_mode
                        write_master_plc = True
                        allow_start = True
                        update_master_ui()
                        scan_ser.reset_input_buffer()
                        return

                    ret = check_dmc_internal(barcode)
                    ret1 = checkdmc(barcode)
                    if not ret1.get('status'):   # False hoặc None đều bị bắt
                        scan_ser.reset_input_buffer()  # Xóa sạch dữ liệu còn sót trong cổng COM
                        messagebox.showerror('Lỗi', 'Không có dữ liệu gia công')
                        return
                    line_no = ret1["data"]["lineNo"]
                    dateshift = ret1["data"]["dateShift"]
                    if ret['status'] and ret1['status']:
                        dmc_internal = barcode
                        master_mode = None
                        allow_start = True
                        update_master_ui()
                        print(line_no,dateshift)
                    else:
                        scan_ser.reset_input_buffer()
                        messagebox.showerror('Error',ret['message'])
                        return
    except Exception as e:
        Systemp_log(traceback.format_exc()).append_new_line()
        try:
            scan_ser.close()
        except:
            pass
        errorlbl.config(bg='#f00',text=str(e))
        # messagebox.showinfo("Lỗi",e)
    finally:    
        window.after(1000,read_scanner)

def update_dmc(): #chỉ xài được khi đã lưu mã DMC vào hệ thống và kh update đc dmc cho 2 bảng air_tight và đóng pin
    def xu_ly_update():
        dmc_internal_val = et_inter.get().strip()
        dmc_original_val = et_ori.get().strip()

        if not dmc_internal_val or not dmc_original_val:
            messagebox.showwarning("Thiếu dữ liệu", "Vui lòng nhập đủ 2 mã")
            return

        if not messagebox.askyesno("Xác nhận", "Chỉ được Update DMC khi có dữ liệu Laser trên hệ thống.\n\nBạn xác nhận đã có dữ liệu Laser?"):
            return

        ket_qua = {}
        loi = []

        # Gọi API 1: update AIR_TIGHT (Barcode)
        try:
            res1 = requests.post(
                f"{api_host_url}Airtight/update_airtight_dmc",
                json={"Barcode": dmc_original_val, "dmc_internal": dmc_internal_val},
                timeout=5
            )
            data1 = res1.json()
            if data1.get("status"):
                ket_qua["AIR_TIGHT"] = "thành công"
            else:
                ket_qua["AIR_TIGHT"] = data1.get("message", "thất bại")
        except Exception as e:
            loi.append(f"AIR_TIGHT: {e}")

        # Gọi API 2: update DONG_BIN (DMC_product)
        try:
            res2 = requests.post(
                f"{api_host_url}Airtight/update_dongbin_dmc",
                json={"DMC_product": dmc_original_val, "dmc_internal": dmc_internal_val},
                timeout=5
            )
            data2 = res2.json()
            if data2.get("status"):
                ket_qua["DONG_BIN"] = "thành công"
            else:
                ket_qua["DONG_BIN"] = data2.get("message", "thất bại")
        except Exception as e:
            loi.append(f"DONG_BIN: {e}")

        if loi:
            messagebox.showerror("Lỗi kết nối", "\n".join(loi))
            return

        chi_tiet = "\n".join(f"{bang}: {trang_thai}" for bang, trang_thai in ket_qua.items())
        messagebox.showinfo("Kết quả", f"Đổi '{dmc_internal_val}' -> '{dmc_original_val}'\n\n{chi_tiet}")
        popup.destroy()

    popup = Toplevel(window)
    popup.grab_set()
    popup.title("Update DMC")
    popup.geometry("350x150")

    Label(popup, text="DMC Internal:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
    et_inter = Entry(popup,width=35)
    et_inter.grid(row=0, column=1, padx=10, pady=10)

    Label(popup, text="DMC Original:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
    et_ori = Entry(popup,width=35)
    et_ori.grid(row=1, column=1, padx=10, pady=10)

    btn_update = Button(popup, text="Update", command=xu_ly_update)
    btn_update.grid(row=2, column=0, columnspan=2, pady=10)

    et_inter.focus()

window = Tk()
window.title('Air Leakage Test - Laser Station')
align_top_center(window, 1920, 1010)
window.config(bg='#F5F5F5')
window.resizable(False,False)
main_menu = Menu(window)
window.configure(menu=main_menu)

edit_menu = Menu(main_menu, tearoff=0)
# Tạo thanh menu
main_menu.add_cascade(label="Settings", menu=edit_menu, font=crfont(20))
edit_menu.add_command(label="Update DMC", command=update_dmc ,font=crfont(15))

labeltitle = Label(window,text="Air Leakage Test - Laser Station",font=crfont(30),fg='#000000',anchor=W,bg='#F5F5F5')
labeltitle.place(x=720,y=10)

img_logo = Canvas(window,width=210,height=65,bg='#F5F5F5', highlightthickness=0)
img_logo.place(x=25,y=0)
img1 = ImageTk.PhotoImage(Image.open('Logo.png'))
img_logo.create_image(105,30,image=img1)

img_clock= Canvas(window,width=21,height=21,bg='#F5F5F5', highlightthickness=0)
img_clock.place(x=1680,y=27)
img2 = ImageTk.PhotoImage(Image.open('Clock.png'),size=(20,20))
img_clock.create_image(10,10,image=img2)

lab_time = Label(window, text=str(datetime.datetime.now())[:-7],font=("bold"))
lab_time.place(x=1710,y=25)

style = ttk.Style()

style.theme_use('clam')

style.configure('Treeview', rowheight=34)

style.configure("Treeview.Heading", foreground="#ffffff", background="#00B4E5",bordercolor="#ffffff", borderwidth=1)
def update_top10_leak():
    """
    Gọi API lấy 10 bản ghi leak gần nhất và hiển thị lên treeview trv_leak.
    """
    try:
        response = requests.get(api_host_url + "Airtight/get_leak_data")
        resp_json = response.json()
        if resp_json.get("status"):
            leak_data_list = resp_json.get("data", [])
            quality_today = resp_json.get("quality_today", {"OK": 0, "NG": 0})

            # Xóa tất cả dòng cũ trước khi thêm mới
            for item in trv_leak.get_children():
                trv_leak.delete(item)
            # Đưa dữ liệu vào treeview, lấy đúng cột thực tế
            for i, record in enumerate(leak_data_list, 1):
                # record sẽ là dict chứa như: Barcode, Air_value, Time_Start, Time_Finish, Quality, Note, dmc_internal, dmc_original
                trv_leak.insert(
                    '', 'end',
                    values=(
                        record.get('Barcode', ''),             # Barcode
                        record.get('Air_value', ''),           # Air_value
                        record.get('Quality', ''),             # Quality
                        record.get('Time_Finish', ''),         # Time_Finish
                        record.get('Time_Start', ''),          # Time_Start
                        record.get('Note', ''),                # Note
                    )
                )

            qty_leak_lbl.config(text=str(quality_today.get("OK", 0)))
            qty_leak_lbl_ng.config(text=str(quality_today.get("NG", 0)))
        else:
            messagebox.showerror("Lỗi", f"Lấy dữ liệu leak thất bại: {resp_json.get('message','')}")
    except Exception as e:
        print("Lỗi khi gọi API get_leak_data:", e)
        messagebox.showerror("Lỗi", f"Lỗi khi lấy dữ liệu leak: {e}")

    window.after(1000, update_top10_leak)  # Cập nhật mỗi giây

def update_top10_pin():
    """
    Gọi API lấy 10 bản ghi pin gần nhất và hiển thị lên treeview trv_pin.
    API: Airtight/get_pin_data
    """
    try:
        response = requests.get(api_host_url + "Airtight/get_pin_data")
        resp_json = response.json()
        if resp_json.get("status"):
            pin_data_list = resp_json.get("data", [])
            quality_today = resp_json.get("quality_today", {"OK": 0, "NG": 0})

            # Xóa tất cả dòng cũ trước khi thêm mới
            for item in trv_pin.get_children():
                trv_pin.delete(item)
            # Đưa dữ liệu vào treeview
            for i, record in enumerate(pin_data_list, 1):
                # record có các trường: DMC_product, TimeStart, TimeFinish, Result
                trv_pin.insert(
                    '', 'end',
                    values=(
                        record.get("DMC_product", ""),
                        record.get("TimeStart", ""),
                        record.get("TimeFinish", ""),
                        record.get("Result", ""),
                    )
                )
            qty_pin_lbl.config(text=str(quality_today.get("OK", 0)))
            qty_pin_lbl_ng.config(text=str(quality_today.get("NG", 0)))
        else:
            messagebox.showerror("Lỗi", f"Lấy dữ liệu pin thất bại: {resp_json.get('message','')}")
    except Exception as e:
        print("Lỗi khi gọi API get_pin_data:", e)
        messagebox.showerror("Lỗi", f"Lỗi khi lấy dữ liệu pin: {e}")

    window.after(1000, update_top10_pin)

def update_top10_laser():
    """
    Gọi API lấy 10 bản ghi laser gần nhất và hiển thị lên treeview trv_laser.
    API: Airtight/get_laser_data
    """
    try:
        response = requests.get(api_host_url + "Laser/get_laser_data")
        resp_json = response.json()
        if resp_json.get("status"):
            laser_data_list = resp_json.get("data", [])
            quality_today = resp_json.get("quality_today", {"OK": 0, "NG": 0})

            for item in trv_laser.get_children():
                trv_laser.delete(item)
            for i, record in enumerate(laser_data_list, 1):
                # record có các trường: DMC, dmc_ori, dmc_scan, time_laser, result, status
                trv_laser.insert(
                    '', 'end',
                    values=(
                        record.get("DMC_Internal", ""),
                        record.get("dmc_original", ""),
                        record.get("dmc_scan", ""),
                        record.get("TimeSave", ""),
                        record.get("result", ""),
                        record.get("status", "")
                    )
                )
            qty_laser_lbl.config(text=str(quality_today.get("OK", 0)))
            qty_laser_lbl_ng.config(text=str(quality_today.get("NG", 0)))
        else:
            messagebox.showerror("Lỗi", f"Lấy dữ liệu laser thất bại: {resp_json.get('message','')}")
    except Exception as e:
        print("Lỗi khi gọi API get_laser_data:", e)
        messagebox.showerror("Lỗi", f"Lỗi khi lấy dữ liệu laser: {e}")

    window.after(1000, update_top10_laser)

fr_data_leak = Frame(window,width=930,height=430,bg='#fff', highlightthickness=0)
fr_data_leak.place(x=20,y=560)
lb_leak_data = Label(fr_data_leak,text="Data Table of Air Leakage",font=crfont(20),fg='#000000',anchor=CENTER,bg='#FFFFFF')
lb_leak_data.place(x=0,y=5,width=930)

# Định nghĩa lại treeview leak cho đúng các trường thực tế từ API
# Treeview columns match API fields: "Barcode", "Air_value", "Note", "Quality", "Time_Finish", "Time_Start"
leak_columns = ("barcode", "air", "quality", "finish", "start", "note")
trv_leak = ttk.Treeview(fr_data_leak, columns=leak_columns, show="headings")

trv_leak.heading("barcode", text="Barcode")
trv_leak.heading("air", text="Air")
trv_leak.heading("quality", text="Quality")
trv_leak.heading("finish", text="TimeFinish")
trv_leak.heading("start", text="TimeStart")
trv_leak.heading("note", text="Note")

trv_leak.column("barcode", anchor=CENTER, width=190)
trv_leak.column("air", anchor=CENTER, width=60)

trv_leak.column("quality", anchor=CENTER, width=70)
trv_leak.column("finish", anchor=CENTER, width=149)
trv_leak.column("start", anchor=CENTER, width=149)
trv_leak.column("note", anchor=CENTER, width=160)

trv_leak.grid(row=0, column=0,padx=(20, 0), pady=60, sticky="nsew")
trv_leak.place(x=70, y=50, height=360)


fr_data_pin = Frame(window,width=930,height=430,bg='#fff', highlightthickness=0)
fr_data_pin.place(x=970,y=560)
label_pin = Label(fr_data_pin, text="Data Table of Pin", font=crfont(20), fg='#000000', anchor=CENTER, bg='#FFFFFF')
label_pin.place(x=0, y=5, width=930)

# Chỉ có các cột như trong ảnh: DMC_product, TimeStart, TimeFinish, Result
pin_columns = ("dmc_product", "timestart", "timefinish", "result")
trv_pin = ttk.Treeview(fr_data_pin, columns=pin_columns, show="headings")

trv_pin.column("dmc_product", anchor=CENTER, width=300)
trv_pin.column("timestart", anchor=CENTER, width=200)
trv_pin.column("timefinish", anchor=CENTER, width=200)
trv_pin.column("result", anchor=CENTER, width=100)

trv_pin.heading("dmc_product", text="DMC_product")
trv_pin.heading("timestart", text="TimeStart")
trv_pin.heading("timefinish", text="TimeFinish")
trv_pin.heading("result", text="Result")

trv_pin.grid(row=0, column=0, padx=(20, 0), pady=60, sticky="nsew")
trv_pin.place(x=65, y=50, height=360)

fr_data = Frame(window,width=930,height=480,bg='#fff', highlightthickness=0)
fr_data.place(x=970,y=70)
cv6_lbl = Label(fr_data,text="Data Table of Laser",font=crfont(20),fg='#000000',anchor=CENTER,bg='#FFFFFF')
cv6_lbl.place(x=0,y=5,width=930)

# các cột như này: machine, DMC, dmc_ori, dmc_scan, time_laser, result, status
laser_columns = ( "dmc", "dmc_ori", "dmc_scan", "time_laser", "result", "status")
trv_laser = ttk.Treeview(fr_data, columns=laser_columns, show="headings")

trv_laser.column("dmc",        anchor=CENTER, width=185)
trv_laser.column("dmc_ori",    anchor=CENTER, width=185)
trv_laser.column("dmc_scan",   anchor=CENTER, width=185)
trv_laser.column("time_laser", anchor=CENTER, width=148)
trv_laser.column("result",     anchor=CENTER, width=60)
trv_laser.column("status",     anchor=CENTER, width=110)

trv_laser.heading("dmc",        text="DMC")
trv_laser.heading("dmc_ori",    text="DMC_ori")
trv_laser.heading("dmc_scan",   text="DMC_scan")
trv_laser.heading("time_laser", text="TimeLaser")
trv_laser.heading("result",     text="Result")
trv_laser.heading("status",     text="Status")

trv_laser.grid(row=0, column=0, padx=(20, 0), pady=60, sticky="nsew")
trv_laser.place(x=30, y=50, height=360)

fr_3d = Frame(window,width=930,height=480,bg='#FFFFFF', highlightthickness=0)
fr_3d.place(x=20,y=70)
img_3d = Canvas(fr_3d,width=480,height=340,bg='#FFFFFF', highlightthickness=0)
img_3d.place(x=10,y=10)
img3d = ImageTk.PhotoImage(Image.open('01030.jpg').resize((480,340)))
img_3d.create_image(240,170,image=img3d)

fr_quantity = Frame(fr_3d,width=420,height=340,bg='#FFFFFF', highlightthickness=0)
fr_quantity.place(x=500,y=10)
qty_leak = Label(fr_quantity,text="Quantity Leak:",font=crfont(18),fg='#000000',anchor=W,bg='#FFFFFF')
qty_leak.place(x=10,y=20) 
qty_leak_lbl = Label(fr_quantity,text="0",font=crfont(25),fg='#006600',anchor=W,bg='#FFFFFF')
qty_leak_lbl.place(x=225,y=13)    
qty_leak_lbl_ng = Label(fr_quantity,text="0",font=crfont(25),fg='#FF0000',anchor=W,bg='#FFFFFF')
qty_leak_lbl_ng.place(x=300,y=13)   

qty_pin = Label(fr_quantity,text="Quantity Pin:",font=crfont(18),fg='#000000',anchor=W,bg='#FFFFFF')
qty_pin.place(x=10,y=60)
qty_pin_lbl = Label(fr_quantity,text="0",font=crfont(25),fg='#006600',anchor=W,bg='#FFFFFF')
qty_pin_lbl.place(x=225,y=53)
qty_pin_lbl_ng = Label(fr_quantity,text="0",font=crfont(25),fg='#FF0000',anchor=W,bg='#FFFFFF')
qty_pin_lbl_ng.place(x=300,y=53)

qty_laser = Label(fr_quantity,text="Quantity Laser:",font=crfont(18),fg='#000000',anchor=W,bg='#FFFFFF')
qty_laser.place(x=10,y=100) 
qty_laser_lbl = Label(fr_quantity,text="0",font=crfont(25),fg='#006600',anchor=W,bg='#FFFFFF')
qty_laser_lbl.place(x=225,y=93)    
qty_laser_lbl_ng = Label(fr_quantity,text="0",font=crfont(25),fg='#FF0000',anchor=W,bg='#FFFFFF')
qty_laser_lbl_ng.place(x=300,y=93)   

# Thêm biến trạng thái bypass
bypass_enabled = False

def toggle_bypass(event=None):
    global bypass_enabled
    bypass_enabled = not bypass_enabled
    # Change color based on state
    if bypass_enabled:
        bypass_circle.itemconfig(bypass_oval, fill="#28a745")  # Green
    else:
        bypass_circle.itemconfig(bypass_oval, fill="#ff0000")  # Grey

# Vẽ nút tròn nhỏ (20x20), dùng Canvas, trạng thái màu
# Nút tròn to hơn, màu viền trùng màu fill (bình thường xám, bật xanh lá)
BYPASS_CIRCLE_SIZE = 44  # bự hơn bản cũ (38) một chút, dùng chung cho Test Mode & Master Mode
BYPASS_OVAL_PADDING = 5

bypass_circle = Canvas(fr_quantity, width=BYPASS_CIRCLE_SIZE, height=BYPASS_CIRCLE_SIZE, bg="#FFFFFF", highlightthickness=0, cursor="hand2")
# mặc định màu đỏ, outline trùng màu fill
bypass_oval = bypass_circle.create_oval(
    BYPASS_OVAL_PADDING,
    BYPASS_OVAL_PADDING,
    BYPASS_CIRCLE_SIZE-BYPASS_OVAL_PADDING,
    BYPASS_CIRCLE_SIZE-BYPASS_OVAL_PADDING,
    fill="#ff0000",
    outline="#ff0000",
    width=3,
)
bypass_circle.place(x=160, y=152)

def toggle_bypass(event=None):
    global bypass_enabled
    bypass_enabled = not bypass_enabled
    if bypass_enabled:
        bypass_circle.itemconfig(bypass_oval, fill="#28a745", outline="#28a745")  # xanh lá
    else:
        bypass_circle.itemconfig(bypass_oval, fill="#ff0000", outline="#ff0000")  # đỏ

bypass_circle.bind("<Button-1>", toggle_bypass)

bypass_label = Label(fr_quantity, text="Test Mode ", font=crfont(18), fg="#000", bg="#FFFFFF", anchor=W)
bypass_label.place(x=10, y=159)


laser_manual_btn = Frame(fr_quantity, bg="#f5f5f5", highlightbackground="#00B4E5", highlightthickness=2, bd=0, cursor="hand2")
laser_manual_btn.place(x=10, y=210, width=195, height=40)
laser_manual_label = Label(laser_manual_btn, text="Laser Manual", font=crfont(18), fg="#000", bg="#f5f5f5", anchor=W)
laser_manual_label.pack(fill="both", expand=True)
laser_manual_label.bind("<Button-1>", laser_manual)

master_label = Label(fr_quantity, text="Master Mode", font=crfont(18), fg="#000", bg="#FFFFFF", anchor=W)
master_label.place(x=10, y=272)

master_circle = Canvas(fr_quantity, width=BYPASS_CIRCLE_SIZE, height=BYPASS_CIRCLE_SIZE, bg="#FFFFFF", highlightthickness=0)
master_oval = master_circle.create_oval(
    BYPASS_OVAL_PADDING,
    BYPASS_OVAL_PADDING,
    BYPASS_CIRCLE_SIZE - BYPASS_OVAL_PADDING,
    BYPASS_CIRCLE_SIZE - BYPASS_OVAL_PADDING,
    fill="#ff0000",
    outline="#ff0000",
    width=3,
)
master_circle.place(x=190, y=265)

def update_master_ui():
    """Đồng bộ đèn và nhãn Master Mode trên giao diện."""
    if master_mode:
        color = "#28a745"
        text = master_mode.replace("Master ", "Master: ")
    else:
        color = "#ff0000"
        text = "Master Mode"
    master_circle.itemconfig(master_oval, fill=color, outline=color)
    master_label.config(text=text, fg=color if master_mode else "#000")


fr_barcode = Frame(fr_3d,width=930,height=200,bg='#FFFFFF', highlightthickness=0)
fr_barcode.place(x=10,y=360)

cv_barcode_internal = Canvas(fr_barcode,bg='#EFFBFF', highlightthickness=0)
cv_barcode_internal.place(x=0,y=0,width=910,height=40) 
barcodelbl_internal = Label(fr_barcode,text="Internal:",font=crfont(20),fg='#000000',anchor=W,bg='#EFFBFF')
barcodelbl_internal.place(x=40,y=6,height=28) 
cv3_barcode1_internal = Label(fr_barcode,text='',font=crfont(22),bg='#FFFFFF', highlightthickness=0,anchor=CENTER)
cv3_barcode1_internal.place(x=180,y=4,width=720,height=32)

cv_barcode_original = Canvas(fr_barcode,bg='#EFFBFF', highlightthickness=0)
cv_barcode_original.place(x=0,y=60,width=910,height=40) 
barcodelbl_original = Label(fr_barcode,text="Original:",font=crfont(20),fg='#000000',anchor=W,bg='#EFFBFF')
barcodelbl_original.place(x=40,y=66,height=28) 
cv3_barcode1_original = Label(fr_barcode,text='',font=crfont(22),bg='#FFFFFF', highlightthickness=0,anchor=CENTER)
cv3_barcode1_original.place(x=180,y=64,width=720,height=32)


errorlbl = Label(fr_data,text="",font=crfont(20),fg='#000000',anchor=CENTER,bg='#fff')
errorlbl.place(x=40,y=430,width=845,height=40) 

img3 = ImageTk.PhotoImage(Image.open('muiten.png'),size=(20,20))

threading.Thread(target=Machine1).start()
selectscan()
selectmeter()
read_leak()
read_scanner()
update_top10_leak()
update_top10_laser()
update_top10_pin()
window.mainloop()

# pyinstaller --onefile --add-binary 'snap7.dll;.'  plc.py