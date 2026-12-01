@Airtight.route('/create_dmc_original', methods=['POST'])
def create_dmc_original_api():
    try:
        data = request.get_json() or {}
        product = data.get('product', '')
        dmc_internal = data.get('dmc_internal', '')
        if product == 'A2410030':
            model = data.get('model', '')
            revision = data.get('revision', '')
            line = data.get('line', '')
            program = data.get('program', '')

            required_fields = ['product', 'dmc_internal', 'model', 'revision', 'line', 'program']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({
                        "data": None,
                        "message": f"Thiếu trường {field}.",
                        "status": False
                    }), 400
        else:
            vulcan_duns_number = data.get('vulcan_duns_number', '')
            part_number = data.get('part_number', '')
            revision = data.get('revision', '')

            required_fields = ['product', 'dmc_internal', 'vulcan_duns_number', 'revision', 'part_number']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({
                        "data": None,
                        "message": f"Thiếu trường {field}.",
                        "status": False
                    }), 400
        # Tạo mã Qrcode theo cấu trúc giống plc.py:
        # Qrcode = Mabanve+Maphienban+Line+datestr+serial+cncprog
        # datestr = yyMMdd
        conn = pyodbc.connect('Driver={SQL Server}; Server=127.0.0.1;uid=sa;pwd=1234; Database=QC;Trusted_Connection=No;')
        cursor = conn.cursor()
     # thuc=pd.read_sql("Select*From Serial_laser",conn)
        cursor.execute("Select Serial From Serial_laser where NameProduct ='"+product+"'")
        Data = cursor.fetchall()
        i=str(Data[0][0]+1)
        cursor.execute("UPDATE Serial_laser SET Serial = '"+i+"'where NameProduct ='"+product+"'")
        conn.commit()
        serial = Data[0][0]
        if product == 'A2410030':
            datestr = datetime.datetime.now().strftime('%y%m%d')
            
            qrcode = f"{model}{revision}{line}{datestr}{serial:04d}{program}"
            # qrcode = f"{model}{revision}008260825{serial:04d}{program}"

            resp_data = {
                "dmc_original": qrcode,
                "product": product,
                "dmc_internal": dmc_internal,
                "model": model,
                "revision": revision,
                "line": line,
                "program": program,
                "serial": serial,
                "date": datestr
            }
        elif product == 'A2504037':
            datestr = datetime.datetime.now().strftime('%y%j')
            if dmc_internal[-10] == '-':
                qrcode = f"{vulcan_duns_number}{part_number}{revision}{datestr}{serial:04d}{dmc_internal[-8:]}"
            else:
                qrcode = f"{vulcan_duns_number}{part_number}{revision}{datestr}{serial:04d}{dmc_internal[-9:-1]}"

            resp_data = {
                "dmc_original": qrcode,
                "product": product,
                "dmc_internal": dmc_internal,
                "revision": revision,
                "serial": serial,
                "date": datestr
            }      
        else:
            datestr = datetime.datetime.now().strftime('%y%j')
            qrcode = f"{vulcan_duns_number}{part_number}{revision}{datestr}{serial:04d}{dmc_internal[-8:]}"

            resp_data = {
                "dmc_original": qrcode,
                "product": product,
                "dmc_internal": dmc_internal,
                "revision": revision,
                "serial": serial,
                "date": datestr
            }
        return jsonify({
            "data": resp_data,
            "message": "Tạo DMC original thành công",
            "status": True
        }), 200

    except Exception as e:
        return jsonify({
            "data": None,
            "message": str(e),
            "status": False
        }), 500