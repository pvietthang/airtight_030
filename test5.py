import pyodbc
from flask import jsonify, request


def update_airtight_dmc():
    try:
        data = request.get_json() or {}

        record_id = data.get('id')
        dmc_product = data.get('Barcode')
        dmc_internal = data.get('dmc_internal')

        if not dmc_product or not (record_id or dmc_internal):
            return jsonify({
                "data": None,
                "message": "Vui lòng cung cấp đủ Barcode mới và (id hoặc dmc_internal).",
                "status": False
            }), 400

        conn = pyodbc.connect('Driver={SQL Server}; Server=127.0.0.1;uid=sa;pwd=1234; Database=QC;Trusted_Connection=No;', timeout=1)
        if not conn:
            return jsonify({
                "data": None,
                "message": "Không thể kết nối database",
                "status": False
            }), 500

        cursor = conn.cursor()

        # TH1: Chạy tự động (có id)
        if record_id:
            update_query = """
                UPDATE AIR_TIGHT
                SET Barcode = ?
                WHERE id = ?
            """
            cursor.execute(update_query, dmc_product, record_id)
        # TH2: Update tay (có dmc_internal)
        else:
            update_query = """
                UPDATE AIR_TIGHT
                SET Barcode = ?
                WHERE id = (
                    SELECT TOP 1 id FROM AIR_TIGHT 
                    WHERE Barcode = ? AND Quality = 'OK' 
                    ORDER BY id DESC
                )
            """
            cursor.execute(update_query, dmc_product, dmc_internal)

        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({
                "data": None,
                "message": "Không tìm thấy bản ghi phù hợp để cập nhật.",
                "status": False
            }), 404

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "data": {
                "id": record_id,
                "DMC_product": dmc_product
            },
            "message": "Cập nhật DMC_product thành công",
            "status": True
        }), 200

    except Exception as e:
        return jsonify({
            "data": None,
            "message": str(e),
            "status": False
        }), 500


def update_dongbin_dmc():
    try:
        data = request.get_json() or {}

        record_id = data.get('id', None)
        dmc_product = data.get('DMC_product', None)
        dmc_internal = data.get('dmc_internal', None)

        if not dmc_product or not (record_id or dmc_internal):
            return jsonify({
                "data": None,
                "message": "Vui lòng cung cấp đủ Barcode mới và (id hoặc dmc_internal).",
                "status": False
            }), 400

        conn = pyodbc.connect('Driver={SQL Server}; Server=127.0.0.1;uid=sa;pwd=1234; Database=QC;Trusted_Connection=No;', timeout=1)
        if not conn:
            return jsonify({
                "data": None,
                "message": "Không thể kết nối database",
                "status": False
            }), 500

        cursor = conn.cursor()

        if record_id:
            update_query = """
                UPDATE DONG_BIN
                SET DMC_product = ?
                WHERE id = ?
            """
            cursor.execute(update_query, dmc_product, record_id)
        else:
            update_query = """
                UPDATE DONG_BIN
                SET DMC_product = ?
                WHERE id = (
                    SELECT TOP 1 id FROM DONG_BIN 
                    WHERE DMC_product = ? AND Result = 'OK' 
                    ORDER BY id DESC
                )
            """
            cursor.execute(update_query, dmc_product, dmc_internal)

        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({
                "data": None,
                "message": "Không tìm thấy bản ghi phù hợp để cập nhật.",
                "status": False
            }), 404

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "data": {
                "id": record_id,
                "DMC_product": dmc_product
            },
            "message": "Cập nhật DMC_product thành công",
            "status": True
        }), 200

    except Exception as e:
        return jsonify({
            "data": None,
            "message": str(e),
            "status": False
        }), 500