import requests
payl={
            "product":"A2410030",
            "dmc_internal":"4918012370016424-F06260505025",
            "model":"4999666610",
            "revision": "04",
            "line": "003",
            "program": "28"
  }
api_host_url = "http://192.168.8.59:5000/api/v1/"
ret = requests.post(url=api_host_url+'Airtight/'+'create_dmc_original',json=payl)
print(ret.json())



if get["status"]:
            line_no = get["data"]["lineNo"]
            return True
        else:
            messagebox.showerror("Lỗi Mã","Không tồn tại DMC")
            return False