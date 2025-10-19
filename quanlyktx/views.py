from django.shortcuts import render,redirect,get_object_or_404,reverse
from django.http import HttpResponse
from .models import TTSVDangky, loaiphong, taikhoansinhvien,Phong,ttsinhvien,baocao,thongbao,xemthongbao,thongtinthanhtoan
from datetime import datetime
from django.utils import timezone
import base64
from django.contrib import messages
from django.db.models import Q
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse

# Create your views here.
def home(request):
    return render(request,'app/home.html')
def login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        tai_khoan = taikhoansinhvien.objects.all()  

        for tk in tai_khoan:
            if tk.Username == username and tk.Password == password:
                request.session['username'] = tk.Username  # Lưu username vào session
                request.session['role'] = tk.role  # Lưu role vào session
                if tk.role == True:
                    return redirect('/home_admin')  # Chuyển hướng đến trang admin
                else:
                    return redirect('/home_sv')  # Chuyển hướng đến trang sinh viên
    return render(request, 'app/login.html')
def home_sv(request):
    username = request.session.get('username', '')
    try:
        sv = ttsinhvien.objects.get(MaSV=username)
    except ttsinhvien.DoesNotExist:
        return redirect('/login')  # Tránh lỗi nếu sinh viên không tồn tại
    # Lấy số lượng thông báo chưa đọc của sinh viên này
    unread_notifications = xemthongbao.objects.filter(sinhvien=sv, da_xem=False).count()

    return render(request, 'app/home_sv.html', {
        'username': username,
        'unread_notifications': unread_notifications,
    })
def xem_thongbao(request):
    username = request.session.get('username', '')
    try:
        sv = ttsinhvien.objects.get(MaSV=username)
    except ttsinhvien.DoesNotExist:
        return redirect('/login')

    # Lấy toàn bộ thông báo
    all_tb = thongbao.objects.all().order_by('-ngaygui')

    thongbaos = []
    for tb in all_tb:
        xem, created = xemthongbao.objects.get_or_create(sinhvien=sv, thongbao=tb)
        if not xem.da_xem:
            xem.da_xem = True
            xem.ngay_xem = datetime.now()
            xem.save()
        thongbaos.append({
            'tieude': tb.tieude,
            'noidung': tb.noidung,
            'ngaygui': tb.ngaygui,
            'da_xem': xem.da_xem,
            'ngay_xem': xem.ngay_xem,
        })

    return render(request, 'app/xemthongbao.html', {
        'thongbaos': thongbaos,
    })

def danh_sach_phong(request):
    role= request.session.get('role', False)  # Lấy role từ session
    username= request.session.get('username', '')
    ds_phong = Phong.objects.select_related('IDloaiphong').all()
    return render(request, 'app/danhsachphong.html', {'ds_phong': ds_phong,'role': role,'username': username})
def danh_sach_sinhvientheophong(request):
    if request.method == "POST":
        name = request.POST.get("name")
        if(name=='editSV'):
            masv = request.POST.get("MaSV")
            print("masv",masv)
            return redirect(reverse("suathongtinSV") + f"?MaSV={masv}")

    else:
        sophong = request.GET.get("sophong") 
        username = request.session.get('username', '')
        role= request.session.get('role', False)  # Lấy role từ session
        danh_sach_sinhvien = ttsinhvien.objects.filter(Sophong=sophong)
        return render(request, 'app/danhsachsinhvientheophong.html', {'sinhvienList': danh_sach_sinhvien, 'username': username, 'role': role})
def danhsachsv(request):
    danh_sach = ttsinhvien.objects.all()
    
    context = {
        'danh_sach': danh_sach  # Truyền danh sách sinhvien vào context
    }
    return render(request, 'app/danhsachsv.html', context)
def Baocao(request):
    username = request.session.get('username', '')
    if request.method == "POST":
        noidung = request.POST.get("noidung")
        file_anh = request.FILES.get("anhbc")  # Đọc file ảnh từ form
        ngaybaocao = timezone.now ()  # Lấy thời gian hiện tại
        tinhtrang = "Đã gửi cho quản lý"
        try:
            sinhvien = ttsinhvien.objects.get(MaSV=username)

            # Đọc dữ liệu nhị phân từ ảnh nếu có upload
            if file_anh:
                anh_data = file_anh.read()
            else:
                anh_data = None

            baocao.objects.create(
                MaSV=sinhvien,
                Noidung=noidung,
                Ngaybaocao=ngaybaocao,
                Tinhtrang="Đã gửi cho quản lý",
                AnhBC=anh_data
            )
            message = "Báo cáo đã được gửi thành công!"
        except ttsinhvien.DoesNotExist:
            message = "Mã sinh viên không tồn tại!"

        return render(request, 'app/baocao.html', {
            'username': username,
            'message': message
        })

    return render(request, 'app/baocao.html', {'username': username})


def xem_baocao(request):
    if 'username' not in request.session:
        return redirect('/login')

    username = request.session['username']
    role = request.session.get('role', False)

    # Xử lý GET request (filter)
    tinh_trang_filter = request.GET.get('tinhtrang')

    # Lọc báo cáo
    if role:  # Admin
        queryset = baocao.objects.all()
        if tinh_trang_filter:
            queryset = queryset.filter(Tinhtrang=tinh_trang_filter)
    else:  # Sinh viên
        queryset = baocao.objects.filter(MaSV=username)
        if tinh_trang_filter:
            queryset = queryset.filter(Tinhtrang=tinh_trang_filter)

    # Xử lý POST request (cập nhật)
    if request.method == 'POST' and role:
        for bc in queryset:
            new_status = request.POST.get(f"tinhtrang_{bc.id}")
            if new_status and new_status != bc.Tinhtrang:
                bc.Tinhtrang = new_status
                bc.save()
        # Sau khi lưu, redirect để tránh resubmit form
        return redirect('xembaocao')

    # Chuẩn bị dữ liệu ảnh
    danh_sach_baocao = list(queryset)  # Ép sang list để có thể thêm thuộc tính
    for bc in danh_sach_baocao:
        if bc.AnhBC:
            bc.AnhBC_base64 = base64.b64encode(bc.AnhBC).decode('utf-8')

    return render(request, 'app/xembaocao.html', {
        'danh_sach_baocao': danh_sach_baocao,
        'is_admin': role,
    })

def guithongbao(request):
    if request.method == 'POST':
        tieude = request.POST.get('tieude')
        noidung = request.POST.get('noidung')
        guicho = request.POST.get('guicho')  # 'tatca' hoặc 'motso'
        masv_list_raw = request.POST.get('masv_list', '')  # chuỗi: MASV1,MASV2,...

        if guicho == 'motso':
            masv_list = [ma.strip() for ma in masv_list_raw.split(',') if ma.strip()]
            invalid_masv = []

            # Kiểm tra mã sinh viên hợp lệ
            for ma in masv_list:
                if not ttsinhvien.objects.filter(MaSV=ma).exists():
                    invalid_masv.append(ma)

            if invalid_masv:
                messages.error(request, f'Mã sinh viên không hợp lệ: {", ".join(invalid_masv)}')
                return redirect('/guithongbao')

            # Tạo thông báo
            thongbao_obj = thongbao.objects.create(
                tieude=tieude,
                noidung=noidung,
                ngaygui=datetime.now()
            )

            # Lấy danh sách sinh viên và tạo bản ghi trong bảng xemthongbao
            danh_sach_sv = ttsinhvien.objects.filter(MaSV__in=masv_list)
            for sinhvien in danh_sach_sv:
                xemthongbao.objects.create(
                    sinhvien=sinhvien,
                    thongbao=thongbao_obj,
                    da_xem=False  # Mặc định là chưa xem
                )
            
            messages.success(request, 'Thông báo đã được gửi thành công!')
        
        else:  # Gửi cho tất cả
            thongbao_obj = thongbao.objects.create(
                tieude=tieude,
                noidung=noidung,
                ngaygui=datetime.now()
            )

            # Lấy tất cả sinh viên và tạo bản ghi trong bảng xemthongbao
            all_sinhvien = ttsinhvien.objects.all()
            for sinhvien in all_sinhvien:
                xemthongbao.objects.create(
                    sinhvien=sinhvien,
                    thongbao=thongbao_obj,
                    da_xem=False  # Mặc định là chưa xem
                )

            messages.success(request, 'Thông báo đã được gửi đến tất cả sinh viên!')

        return redirect('/guithongbao')

    return render(request, 'app/guithongbao.html')

def logout(request):
    request.session.flush()  # Xóa session khi đăng xuất
    return redirect('/dangnhap')
def suathongtinSV(request):
    if request.method == "POST" :
        # Lấy mã sinh viên từ form
        masv = request.POST.get("MaSV")
        sinhvien = get_object_or_404(ttsinhvien, MaSV=masv)

        # Cập nhật thông tin từ form
        sinhvien.TenSV = request.POST.get("tensv", sinhvien.TenSV)
        sinhvien.LopSH = request.POST.get("lsh", sinhvien.LopSH)
        sinhvien.Khoa = request.POST.get("khoa", sinhvien.Khoa)
        sinhvien.SDT = request.POST.get("sdt", sinhvien.SDT)
        sinhvien.Gioitinh = request.POST.get("gioitinh", sinhvien.Gioitinh)

        # Kiểm tra nếu có ảnh mới được tải lên
        if 'anhsv' in request.FILES:
            sinhvien.AnhSV = request.FILES['anhsv'].read()  # Đọc dữ liệu nhị phân từ file ảnh

        # Lưu thông tin vào cơ sở dữ liệu
        sinhvien.save()

        # Thêm thông báo thành công
        messages.success(request, "Đã chỉnh sửa thông tin sinh viên thành công!")
        return redirect(f"/suathongtinSV?MaSV={masv}")

    else:
        # Lấy mã sinh viên từ URL
        masv = request.GET.get("MaSV")
        sinhvien = get_object_or_404(ttsinhvien, MaSV=masv)

        # Hiển thị form chỉnh sửa với thông tin hiện tại
        return render(request, "app/suathongtinSV.html", {"sinhvien": sinhvien})
def phongtrong(request):
    role=None
    ds_phong = Phong.objects.select_related('IDloaiphong').filter(~Q(sogiuongtrong=0))
    return render(request, 'app/danhsachphong.html', {'ds_phong': ds_phong})

def themsinhvien(request):
    sophong = request.GET.get('sophong', '')  # Lấy số phòng từ URL
    phong = get_object_or_404(Phong, sophong=sophong)  # Lấy phòng từ CSDL

    if request.method == "POST":
        masv = request.POST.get("masv")
        tensv = request.POST.get("tensv")
        lopsh = request.POST.get("lopsh")
        gioitinh = request.POST.get("gioitinh")
        sdt = request.POST.get("sodienthoai")
        khoa = request.POST.get("khoa")
        ngay_vao = request.POST.get("ngay_vao")

        # Kiểm tra sinh viên đã tồn tại trong phòng chưa
        sinhvien_tontai = ttsinhvien.objects.filter(MaSV=masv, Sophong=phong).exists()
        if sinhvien_tontai:
            error_message = "Sinh viên đã tồn tại trong phòng này!"
            return render(request, 'app/themsinhvien.html', {"sophong": sophong, "error_message": error_message})  # Dừng tại đây luôn

        # Kiểm tra nếu còn giường trống
        if phong.sogiuongtrong > 0:
            sinhvien = ttsinhvien(
                MaSV=masv, TenSV=tensv, LopSH=lopsh, SDT=sdt,
                Gioitinh=gioitinh, Khoa=khoa, Sophong=phong, ngay_vao=ngay_vao
            )
            sinhvien.save()
            tksv=taikhoansinhvien(
                Username=masv, Password=masv, role=False  # Mặc định là sinh viên
            )
            tksv.save()
            # Giảm số giường trống đi 1
            phong.sogiuongtrong -= 1
            phong.save()

            return redirect('/danhsachsinhvientheophong?sophong=' + sophong)  # Chuyển hướng về danh sách sinh viên theo phòng
        else:
            error_message = "Phòng đã đầy sinh viên!"
            return render(request, 'app/themsinhvien.html', {"sophong": sophong, "error_message": error_message})  # Dừng tại đây luôn

    # Nếu không có lỗi, hiển thị form thêm sinh viên
    return render(request, 'app/themsinhvien.html', {"sophong": sophong})
def delete_sinhvien(request, masv,sophong):
    sinhvien = get_object_or_404(ttsinhvien, MaSV=masv)  # Tìm sinh viên theo MaSV
    sinhvien.delete()  # Xóa sinh viên khỏi database
    phong = get_object_or_404(Phong, sophong=sinhvien.Sophong.sophong)  # Tìm phòng theo số phòng
    phong.sogiuongtrong += 1  # Tăng số giường trống lên 1
    phong.save()  # Lưu thay đổi vào database
    messages.success(request, "Xóa sinh viên thành công.")  # Hiển thị thông báo
    if sophong !=0:
        return redirect(f'/danhsachsinhvientheophong?sophong={sophong}')
    else:

        return redirect('/danhsachsv')  # Chuyển hướng về danh sách sinh viên
def home_admin(request):
    return render(request, 'app/home_admin.html')  # Trang chủ admin
def thongtincanhan(request, masv):
    sinhvien = get_object_or_404(ttsinhvien, MaSV=masv)
    return render(request, 'app/thongtincanhan.html', {'sinhvien': sinhvien})
def nhapdiennuoc(request):
    danh_sach_phong = Phong.objects.all()
    hom_nay = datetime.today().strftime('%Y-%m-%d')

    if request.method == "POST":
        sophong = request.POST.get("sophong")
        ngay_str = request.POST.get("ngay")
        so_dien = int(request.POST.get("so_dien"))
        so_nuoc = int(request.POST.get("so_nuoc"))
        anh_dien = request.FILES.get("anh_dien")
        anh_nuoc = request.FILES.get("anh_nuoc")

        phong = get_object_or_404(Phong, sophong=sophong)
        ngay = datetime.strptime(ngay_str, "%Y-%m-%d").date()

        # Lấy tháng & năm trước
        thang = ngay.month
        nam = ngay.year
        if thang == 1:
            thang_truoc = 12
            nam_truoc = nam - 1
        else:
            thang_truoc = thang - 1
            nam_truoc = nam

        # Tìm chỉ số tháng trước theo tháng/năm
        chiso_cu = (
            thanhtoan.objects.filter(
                phong=phong,
                ngay__year=nam_truoc,
                ngay__month=thang_truoc
            ).order_by('-ngay')  # ưu tiên bản ghi mới nhất
            .first()
        )

        so_dien_truoc = chiso_cu.so_dien if chiso_cu else 0
        so_nuoc_truoc = chiso_cu.so_nuoc if chiso_cu else 0

        # Ngày lưu: chuẩn hóa về ngày đầu tháng để thống nhất
        ngay = ngay.replace(day=1)

        # Tạo bản ghi mới
        cs = thanhtoan(
            phong=phong,
            ngay=ngay,
            so_dien_thang_truoc=so_dien_truoc,
            so_nuoc_thang_truoc=so_nuoc_truoc,
            so_dien=so_dien,
            so_nuoc=so_nuoc,
            anh_dien=anh_dien,
            anh_nuoc=anh_nuoc,
        )
        cs.save()
        
        thongtinthanhtoan.objects.create(
            thanhtoan_ref=cs,
            trang_thai=thongtinthanhtoan.TrangThaiThanhToan.CHUA_THANH_TOAN,
            hinh_thuc_thanh_toan=thongtinthanhtoan.HinhThucThanhToan.TIEN_MAT,
            anh_thanh_toan=None  #để None nếu không có ảnh thanh toán
        )

        messages.success(request, "Đã lưu chỉ số thành công!")
        return redirect("/nhapdiennuoc")

    return render(request, "app/nhapdiennuoc.html", {
        "danh_sach_phong": danh_sach_phong,
        "date_hom_nay": hom_nay
    })
    
from django.http import JsonResponse
from .models import thanhtoan, Phong

from datetime import timedelta

def lay_chi_so_truoc(request):
    sophong = request.GET.get('sophong')
    try:
        phong = Phong.objects.get(sophong=sophong)
        # Lấy bản ghi mới nhất trước ngày hôm nay
        chi_so_truoc = thanhtoan.objects.filter(phong=phong).order_by('-ngay').first()

        if chi_so_truoc:
            return JsonResponse({
                'dien': chi_so_truoc.so_dien,
                'nuoc': chi_so_truoc.so_nuoc
            })
        else:
            return JsonResponse({'dien': 0, 'nuoc': 0})
    except:
        return JsonResponse({'dien': 0, 'nuoc': 0})
    

def thanhtoantien(request):
    username = request.session.get('username', '')
    role = request.session.get('role', '')

    if not username:
        return redirect('dangnhap')  # Chuyển hướng nếu chưa đăng nhập

    # Lấy thông tin sinh viên và phòng
    sinhvien = get_object_or_404(ttsinhvien, MaSV=username)
    phong = sinhvien.Sophong

    if not phong:  # Kiểm tra nếu phòng không tồn tại
        return HttpResponse("Không tìm thấy phòng của sinh viên.")

    loai_phong = phong.IDloaiphong

    # Tính toán các giá trị cơ bản
    tien_phong = loai_phong.Gia
    sogiuong_da_dung = phong.sogiuong - phong.sogiuongtrong

        # Khởi tạo giá trị mặc định
    tien_dien = 0
    tien_nuoc = 0
    chi_so_moi_nhat = None
    
    try:
        # Lấy thông tin điện nước mới nhất - CÁCH AN TOÀN
        chi_so_moi_nhat = thanhtoan.objects.filter(phong_id=phong.sophong).order_by('-ngay').first()
        
        trang_thai_thanh_toan = None
        hinh_thuc_thanh_toan = None
        if chi_so_moi_nhat:
            try:
                anh_dien_url = chi_so_moi_nhat.anh_dien.url if chi_so_moi_nhat and chi_so_moi_nhat.anh_dien else None
                anh_nuoc_url = chi_so_moi_nhat.anh_nuoc.url if chi_so_moi_nhat and chi_so_moi_nhat.anh_nuoc else None

                thongtin = thongtinthanhtoan.objects.get(thanhtoan_ref=chi_so_moi_nhat)
                trang_thai_thanh_toan = thongtin.get_trang_thai_display()  # Trả về 'Chưa thanh toán' / 'Đã thanh toán'...
                hinh_thuc_thanh_toan = thongtin.get_hinh_thuc_thanh_toan_display()  # Trả về 'Tiền mặt' / 'Chuyển khoản'...
            except thongtinthanhtoan.DoesNotExist:
                trang_thai_thanh_toan = "Chưa có thông tin"
        
        
        if chi_so_moi_nhat:
            # Kiểm tra và tính toán tiền điện
            if hasattr(chi_so_moi_nhat, 'so_dien') and hasattr(chi_so_moi_nhat, 'so_dien_thang_truoc'):
                dien_dadung = chi_so_moi_nhat.so_dien - chi_so_moi_nhat.so_dien_thang_truoc
                tien_dien = max(dien_dadung, 0) * 3500  # Đảm bảo không âm
            
            # Kiểm tra và tính toán tiền nước
            if hasattr(chi_so_moi_nhat, 'so_nuoc') and hasattr(chi_so_moi_nhat, 'so_nuoc_thang_truoc'):
                nuoc_dadung = chi_so_moi_nhat.so_nuoc - chi_so_moi_nhat.so_nuoc_thang_truoc
                tien_nuoc = max(nuoc_dadung, 0) * 10000  # Đảm bảo không âm
    
    except Exception as e:
        print(f"Lỗi khi lấy thông tin điện nước: {str(e)}")
        # Có thể ghi log lỗi ở đây
    
    # Tính tổng tiền
    tong_tien = tien_phong + tien_dien + tien_nuoc
    payment = thongtinthanhtoan.objects.filter(thanhtoan_ref=chi_so_moi_nhat).first()
    payment_id = payment.id if payment else None
    
    context = {
        'sinhvien': sinhvien,
        'phong': phong,
        'tien_phong': tien_phong,
        'tien_dien': tien_dien,
        'tien_nuoc': tien_nuoc,
        'tong_tien': tong_tien,
        'sogiuong_da_dung': sogiuong_da_dung,
        'chi_so': chi_so_moi_nhat,
        'trang_thai_thanh_toan': trang_thai_thanh_toan,
        'hinh_thuc_thanh_toan': hinh_thuc_thanh_toan,
        'payment_id': payment_id, 
        'role': role,
        'username': username
    }
    
    return render(request, 'app/thanhtoantien.html', context)

def xac_nhan_thanh_toan(request):
    if request.method == 'POST':
        payment_id = request.POST.get('payment_id')
        proof_image = request.FILES.get('anh_thanh_toan')
        
        try:
            payment = thongtinthanhtoan.objects.get(id=payment_id)
            payment.anh_thanh_toan = proof_image
            payment.trang_thai = thongtinthanhtoan.TrangThaiThanhToan.CHO_DUYET
            payment.hinh_thuc_thanh_toan = 'CK'
            payment.save()
            
            messages.success(request, 'Đã gửi ảnh minh chứng thành công! Quản lý sẽ xác nhận sớm.')
            return redirect('thanhtoantien')  # Đảm bảo URL name này tồn tại
            
        except Exception as e:
            messages.error(request, f'Có lỗi xảy ra: {str(e)}')
            return redirect('thanhtoantien')  # Chuyển hướng ngay cả khi có lỗi
    
    # Nếu không phải POST request, chuyển hướng về trang thanh toán
    return redirect('thanhtoantien')

def dangkyKTX(request):
    if request.method == "POST":
        masv = request.POST.get("MaSV")
        tensv = request.POST.get("TenSV")
        lopsh = request.POST.get("LopSH")
        khoa = request.POST.get("Khoa")
        gioitinh = request.POST.get("GioiTinh")
        sdt = request.POST.get("SDT")
        email = request.POST.get("email")
        ngaydk = datetime.now().date()
        sophong = request.POST.get("Sophong")
        
        phong = get_object_or_404(Phong, sophong=sophong)  # Lấy instance của Phong
        # Kiểm tra sinh viên đã tồn tại trong phòng chưa
        sinhvien_tontai = ttsinhvien.objects.filter(MaSV=masv).exists()
        sinhvien_tontai_dangky = TTSVDangky.objects.filter(MaSV=masv).exists()
        if sinhvien_tontai:
            ds_loai_phong=loaiphong.objects.all()
            ds_phong = Phong.objects.select_related('IDloaiphong').filter(~Q(sogiuongtrong=0))
            messages.error(request, "Sinh viên này đã ở trong KTX!")
            return redirect('dangkyKTX')
        elif sinhvien_tontai_dangky:
            ds_loai_phong=loaiphong.objects.all()
            ds_phong = Phong.objects.select_related('IDloaiphong').filter(~Q(sogiuongtrong=0))
            messages.error(request, "Sinh viên này đã đăng ký KTX trước đó!")
            return redirect('dangkyKTX')
        else:
            # Tạo đối tượng sinh viên mới
            sinhvien = TTSVDangky(
                MaSV=masv, TenSV=tensv, LopSH=lopsh, Khoa=khoa,
                SDT=sdt, Sophong=phong, GioiTinh=gioitinh,
                NgayDangKy=ngaydk, email=email,Tinhtrang='Chưa duyệt'
            )
            if 'AnhSV' in request.FILES:
                sinhvien.AnhSV = request.FILES['AnhSV'].read()
            sinhvien.save()
            ds_loai_phong=loaiphong.objects.all()
            ds_phong = Phong.objects.select_related('IDloaiphong').filter(~Q(sogiuongtrong=0))
            messages.success(request, "Đăng ký ký túc xá thành công. Vui lòng chờ xét duyệt.")
            return redirect('dangkyKTX')
        return;
    else:
        ds_loai_phong=loaiphong.objects.all()
        ds_phong = Phong.objects.select_related('IDloaiphong').filter(~Q(sogiuongtrong=0))
        return render(request, 'app/dangkyKTX.html', {'ds_phong': ds_phong,'ds_loaiphong': ds_loai_phong}) 
    
def danhsachdangky(request):
    role= request.session.get('role', False)  # Lấy role từ session
    ds_dangky = TTSVDangky.objects.all()
    return render(request, 'app/danhsachdangky.html', {'ds_dangky': ds_dangky, 'role': role})

def chitietdangky(request, masv):
    dangky = get_object_or_404(TTSVDangky, MaSV=masv)
    return render(request, 'app/chitietdangky.html', {'dang_ky': dangky})
def doimatkhau(request,masv):
    if request.method == "POST":
        username = masv
        print("masv",username)
        old_password = request.POST.get("oldPassword")
        new_password = request.POST.get("newPassword")
        confirm_password = request.POST.get("confirmPassword")

        # Kiểm tra thông tin đăng nhập
        tai_khoan = taikhoansinhvien.objects.filter(Username=username, Password=old_password).first()
        if tai_khoan:
            if new_password == confirm_password:
                tai_khoan.Password = new_password
                tai_khoan.save()
                messages.success(request, "Đổi mật khẩu thành công!")
            else:
                messages.error(request, "Mật khẩu mới không khớp!")
        else:
            messages.error(request, "Tên đăng nhập hoặc mật khẩu cũ không đúng!")
        return redirect(f'/doimatkhau/{masv}/')

    else:
        return render(request, 'app/doi_mat_khau.html', {'masv': masv})
    # return render(request, 'app/doimatkhau.html')
def xu_ly_dang_ky(request, masv):
    dang_ky = get_object_or_404(TTSVDangky, MaSV=masv)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'duyet':
            dang_ky.Tinhtrang = 'Đã duyệt'
            dang_ky.Lydo = ''
            tieu_de = 'Thông báo duyệt đăng ký KTX'
            noi_dung = f'Sinh viên {masv}, đơn đăng ký KTX của bạn đã được duyệt.'
        elif action == 'huy':
            dang_ky.Tinhtrang = 'Đã từ chối đăng ký'
            ly_do_huy = request.POST.get('ly_do_huy', 'Không có lý do')
            dang_ky.Lydo = ly_do_huy
            tieu_de = 'Thông báo từ chối đăng ký KTX'
            noi_dung = f'Sinh viên {masv}, đơn đăng ký KTX của bạn đã bị từ chối. Lý do: {ly_do_huy}'

        # Lưu thay đổi tình trạng
        dang_ky.save()

        # Gửi email thông báo
        try:
            send_mail(
                tieu_de,
                noi_dung,
                settings.DEFAULT_FROM_EMAIL,
                [dang_ky.email],  # Địa chỉ email của sinh viên
                fail_silently=False,
            )
            messages.success(request, f"Email đã được gửi: {tieu_de}")
        except Exception as e:
            messages.error(request, f"Lỗi khi gửi email: {str(e)}")

        return redirect(reverse('chitietdangky', args=[masv]))
def danh_sach_thanh_toan(request):
    ds_thanh_toan = thongtinthanhtoan.objects.select_related('thanhtoan_ref__phong').all()
    return render(request, 'app/danhsachthanhtoan.html', {'ds_thanh_toan': ds_thanh_toan})
def cap_nhat_trang_thai(request, id):
    if request.method == "POST":
        thanh_toan = get_object_or_404(thongtinthanhtoan, id=id)
        new_status = request.POST.get('trang_thai')
        thanh_toan.trang_thai = int(new_status)  # ✅ ép kiểu về int
        thanh_toan.save()
    return redirect('danh_sach_thanh_toan')

