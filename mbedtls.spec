%global optflags %{optflags} -O3 -Wno-error=unused-but-set-parameter -Wno-error=unknown-warning-option

# (tpg) enable PGO build
%bcond_with pgo

%define major 21
%define cryptomajor 16
%define libname %mklibname %{name}
%define oldlibname %mklibname %{name} 2
%define clibname %mklibname mbedcrypto
%define oldclibname %mklibname mbedcrypto 2
%define xlibname %mklibname mbedx509
%define oldxlibname %mklibname mbedx509 2
%define devname %mklibname %{name} -d

Summary:	An SSL library
Name:		mbedtls
Version:	3.6.8
Release:	2
License:	Apache 2.0
Group:		System/Libraries
Url:		https://github.com/Mbed-TLS/mbedtls
# This is the official download location...
# Source0:	https://tls.mbed.org/download/mbedtls-%{version}-apache.tgz
# Sometimes newer versions can be found here - but they appear to be
# unsupported interim releases on the way to a new branch
#Source0:	https://github.com/ARMmbed/mbedtls/archive/v%{version}/mbedtls-%{version}.tar.gz
Source0:	https://github.com/Mbed-TLS/mbedtls/releases/download/mbedtls-%{version}/mbedtls-%{version}.tar.bz2

BuildRequires:	cmake
BuildRequires:	ninja
BuildRequires:	doxygen
BuildRequires:	graphviz
BuildRequires:	pkgconfig(libcrypto)
BuildRequires:	pkgconfig(libpkcs11-helper-1)
BuildRequires:	pkgconfig(zlib)

%description
mbed TLS (formerly PolarSSL) is an SSL library written in ANSI C.
It makes it easy for developers to include cryptographic and
SSL/TLS capabilities in their (embedded) products with as little
hassle as possible. It is designed to be readable, documented,
tested, loosely coupled and portable.

This package contains mbed TLS programs.

%files
%{_bindir}/*
%doc ChangeLog
%license LICENSE

#----------------------------------------------------------------------------

%package -n %{libname}
Summary:	mbed TLS library
Group:		System/Libraries
%rename %{oldlibname}

%description -n %{libname}
mbed TLS (formerly PolarSSL) is an SSL library written in ANSI C.
It makes it easy for developers to include cryptographic and SSL/TLS
capabilities in their (embedded) products with as little hassle as
possible. It is designed to be readable, documented, tested, loosely
coupled and portable.

This package contains the library itself.

%files -n %{libname}
%{_libdir}/libmbedtls.so.%{major}*
%{_libdir}/libmbedtls.so.%{version}*

#----------------------------------------------------------------------------

%package -n %{clibname}
Summary:	mbed TLS Crypto library
Group:		System/Libraries
%rename %{oldclibname}

%description -n %{clibname}
mbed TLS (formerly PolarSSL) is an SSL library written in ANSI C.
It makes it easy for developers to include cryptographic and SSL/TLS
capabilities in their (embedded) products with as little hassle as
possible. It is designed to be readable, documented, tested, loosely
coupled and portable.

This package contains the library itself.

%files -n %{clibname}
%{_libdir}/libmbedcrypto.so.%{cryptomajor}*
%{_libdir}/libmbedcrypto.so.%{version}*

#----------------------------------------------------------------------------

%package -n %{xlibname}
Summary:	mbed TLS X.509 library
Group:		System/Libraries
%rename %{oldxlibname}

%description -n %{xlibname}
mbed TLS (formerly PolarSSL) is an SSL library written in ANSI C.
It makes it easy for developers to include cryptographic and SSL/TLS
capabilities in their (embedded) products with as little hassle as
possible. It is designed to be readable, documented, tested, loosely
coupled and portable.

This package contains the library itself.

%files -n %{xlibname}
%{_libdir}/libmbedx509.so.*

#----------------------------------------------------------------------------

%package -n %{devname}
Summary:	mbed TLS development files
Group:		Development/C
Requires:	%{libname} = %{EVRD}
Requires:	%{clibname} = %{EVRD}
Requires:	%{xlibname} = %{EVRD}
Provides:	mbedtls-devel = %{EVRD}
Provides:	polarssl-devel = %{EVRD}

%description -n %{devname}
mbed TLS (formerly PolarSSL) is an SSL library written in ANSI C.
It makes it easy for developers to include cryptographic and SSL/TLS
capabilities in their (embedded) products with as little hassle as
possible.

It is designed to be readable, documented, tested, loosely coupled
and portable.

This package contains development files.

%files -n %{devname}
%{_includedir}/%{name}
%{_includedir}/everest
%{_includedir}/psa
%{_libdir}/lib%{name}.so
%{_libdir}/libmbedcrypto.so
%{_libdir}/libmbedx509.so
%{_libdir}/libeverest.so
%{_libdir}/libp256m.so
%{_libdir}/pkgconfig/*.pc
%{_libdir}/cmake/MbedTLS
%doc apidoc
%license LICENSE

#----------------------------------------------------------------------------

%prep
%autosetup -p1

# Enable config options that are invisible to cmake, but can be
# enabled/disabled by editing mbedtls_config.h
enable() {
	sed -i -e "s,^//#define $1,#define $1," include/mbedtls/mbedtls_config.h
}
%ifarch znver1
enable MBEDTLS_HAVE_SSE2
%endif
enable MBEDTLS_SSL_DTLS_SRTP
enable MBEDTLS_THREADING_C
enable MBEDTLS_THREADING_PTHREAD


%build
%if %{with pgo}
export LD_LIBRARY_PATH="$(pwd)"

CFLAGS="%{optflags} -fprofile-generate -Wno-unused-but-set-variable -Wno-documentation" \
CXXFLAGS="%{optflags} -fprofile-generate" \
LDFLAGS="%{build_ldflags} -fprofile-generate" \
%cmake \
	-DMBEDTLS_PYTHON_EXECUTABLE=%{_bindir}/python \
	-DUSE_SHARED_MBEDTLS_LIBRARY:BOOL=ON \
	-DUSE_STATIC_MBEDTLS_LIBRARY:BOOL=OFF \
	-DENABLE_PROGRAMS:BOOL=ON \
	-DENABLE_TESTING:BOOL=ON \
	-DLINK_WITH_PTHREAD:BOOL=ON \
	-G Ninja

%ninja_build

LD_PRELOAD="./build/library/libmbedcrypto.so ./build/library/libmbedx509.so ./build/library/libmbedtls.so ./build/library/libmbedcrypto.so.7" %ninja_test || (cat Testing/Temporary/LastTest.log && exit 1)

unset LD_LIBRARY_PATH
llvm-profdata merge --output=%{name}-llvm.profdata $(find . -type f -name "*.profraw")
PROFDATA="$(realpath %{name}-llvm.profdata)"
rm -f *.profraw
ninja clean

CFLAGS="%{optflags} -fprofile-use=$PROFDATA -Wno-unused-but-set-variable -Wno-documentation" \
CXXFLAGS="%{optflags} -fprofile-use=$PROFDATA" \
LDFLAGS="%{build_ldflags} -fprofile-use=$PROFDATA" \
%else
CFLAGS="%{optflags} -Wno-unused-but-set-variable -Wno-documentation" \
%endif
%cmake \
	-DMBEDTLS_PYTHON_EXECUTABLE=%{_bindir}/python \
	-DUSE_SHARED_MBEDTLS_LIBRARY:BOOL=ON \
	-DUSE_STATIC_MBEDTLS_LIBRARY:BOOL=OFF \
	-DENABLE_PROGRAMS:BOOL=ON \
	-DENABLE_TESTING:BOOL=ON \
	-DLINK_WITH_PTHREAD:BOOL=ON \
	-G Ninja

%ninja_build

# doc
%ninja_build apidoc

%install
%ninja_install -C build

# fix files name
for file in benchmark
do
    mv %{buildroot}%{_bindir}/${file} %{buildroot}%{_bindir}/${file}.mbedtls
done
