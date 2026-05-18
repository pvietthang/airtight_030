@Laser.route('/get_laser_data', methods=['GET'])
def get_laser_data():
    try:
        conn = pyodbc.connect('Driver={SQL Server}; Server=127.0.0.1;uid=sa;pwd=1234; Database=QC;Trusted_Connection=No;', timeout=1)
        if not conn:
            return jsonify({
                "data": None,
                "message": "Không thể kết nối database",
                "status": False
            }), 500

        cursor = conn.cursor()
        # Lấy 10 bản ghi laser gần nhất
        sql_latest_10 = """
            SELECT TOP 10 
                DMC_Internal, dmc_ori, dmc_scan, TimeSave, result, status
            FROM [Laser_Original]
            ORDER BY id DESC
        """
        cursor.execute(sql_latest_10)
        rows = cursor.fetchall()

        # Chuyển đổi dữ liệu sang list of dict
        data_list = []
        columns = [column[0] for column in cursor.description]
        for row in rows:
            data_list.append(dict(zip(columns, row)))

        # Lấy thống kê số lượng OK, NG trong ngày
        sql_quality_summary = """
            SELECT result, COUNT(*) as count
            FROM [Laser_Original]
            WHERE CAST(time_laser AS DATE) = CAST(GETDATE() AS DATE)
            AND (result = 'OK' OR result = 'NG')
            GROUP BY result
        """
        cursor.execute(sql_quality_summary)
        quality_stats_raw = cursor.fetchall()
        quality_summary = {'OK': 0, 'NG': 0}
        for row in quality_stats_raw:
            quality = row[0]
            count = row[1]
            if quality == 'OK':
                quality_summary['OK'] = count
            elif quality == 'NG':
                quality_summary['NG'] = count

        cursor.close()
        conn.close()

        return jsonify({
            "data": data_list,
            "quality_today": quality_summary,
            "message": "Lấy dữ liệu thành công",
            "status": True
        }), 200

    except Exception as e:
        return jsonify({
            "data": None,
            "message": str(e),
            "status": False
        }), 500