# ONLY MAKE CHANGES TO: sunshine.in.spec!

# Create an option to build locally without fetchting own repo
# for sourcing and patching
%{!?with_local:%global with_local 0}

# Source repo
%global author LizardByte
%global source Sunshine
%global sourcerepo https://github.com/SunshineStream/Sunshine
%global tag v2026.914.233613
%global commit 63d35f702ee9e362e43263742981836ec0710384
%global version 2026.914.233613
%global releasetype stable

# Copr repo
%global coprrepo https://github.com/PVermeer/copr_sunshine
%global coprsource copr_sunshine
%global coprbranch main

# Issues ⤵
%undefine _hardened_build

%if "%{releasetype}" == "stable"
Name: sunshine
Conflicts: sunshine-beta
%endif
%if "%{releasetype}" == "beta"
Name: sunshine-beta
Conflicts: sunshine
%endif
Version: %{version}
Release: 4%{?dist}
Summary: Self-hosted game stream host for Moonlight.
License: GPLv3-only
URL: %{sourcerepo}

BuildRequires: cmake
BuildRequires: curl
BuildRequires: gcc
BuildRequires: gcc-c++
BuildRequires: git
BuildRequires: libcap-devel
BuildRequires: libcurl-devel
BuildRequires: libdrm-devel
BuildRequires: libevdev-devel
BuildRequires: libva-devel
BuildRequires: mesa-libgbm-devel
BuildRequires: micromamba
BuildRequires: miniupnpc-devel
BuildRequires: nodejs
BuildRequires: npm
BuildRequires: numactl-devel
BuildRequires: opus-devel
BuildRequires: pipewire-devel
BuildRequires: pulseaudio-libs-devel
BuildRequires: systemd-rpm-macros
BuildRequires: systemd-udev
BuildRequires: vulkan-devel
BuildRequires: glslc
BuildRequires: libXfixes-devel
BuildRequires: libXrandr-devel
BuildRequires: python3-jinja2
BuildRequires: python3-setuptools
BuildRequires: uv
BuildRequires: qt6-qtbase-devel
BuildRequires: qt6-qtsvg-devel
BuildRequires: openssl-devel
BuildRequires: boost-devel
# Dep updates stable -> beta and fedora rawhide ⤵
%if "%{releasetype}" == "stable"
%endif
%if "%{releasetype}" == "beta"
%endif
%if 0%{?fedora} == 43
# Build started failing in this chroot, just temporarly add the missing dep until chroot is eol.
# There are 142 changed files with 6,155 additions and 1,313 deletions between the previous commit...
# Check https://programmerhumor.io/memes/over-engineering for more info!
BuildRequires: libatomic
%endif

%description
Self-hosted game stream host for Moonlight.

%define service_file app-dev.lizardbyte.app.Sunshine.service
%define service_alias sunshine.service
%define service_override sunshine-service-override.conf
%define reenable_service sunshine-reenable.service

%define sourcesdir %{_builddir}/sources
%define sourcedir %{sourcesdir}/%{source}
%define coprdir %{sourcesdir}/%{coprsource}
%define cudadir %{_builddir}/cuda-env

%prep
# Install cuda compiler (nvcc) with mamba (Anaconda packages)
micromamba create -y -p %{cudadir} conda-forge::cuda-nvcc

# To apply working changes handle sources / patches with local changes.
# COPR should clone the commited changes.
%if 0%{?with_local}
  mkdir -p %{coprdir}
  cp -r %{_topdir}/SOURCES/. %{coprdir}

  # Check for prefetched repo's -> significantly speeds up prep when testing
  mkdir -p %{sourcedir}
  if [ "%{releasetype}" = "stable" ] && [ -d %{_topdir}/SOURCES/Sunshine-stable ]; then
    cp -r %{_topdir}/SOURCES/Sunshine-stable/. %{sourcedir}
  elif [ "%{releasetype}" = "beta" ] && [ -d %{_topdir}/SOURCES/Sunshine-beta ]; then
    cp -r %{_topdir}/SOURCES/Sunshine-beta/. %{sourcedir}
  fi
%else
  git clone --branch %{coprbranch} --single-branch --depth=1 %{coprrepo} %{coprdir}
%endif
if [ ! -d %{sourcedir}/.git ]; then
  git clone --depth=1 --no-checkout %{sourcerepo} %{sourcedir}
fi

cd %{sourcedir}
git fetch --depth=1 origin %{commit}
git reset --hard %{commit}
git submodule update --init --depth 1 --recursive
git apply -v %{coprdir}/patches/%{releasetype}/*.patch
cd %{_builddir}

%build
cd %{sourcedir}

export BRANCH=master
export BUILD_VERSION=v%{version}
export COMMIT=%{commit}

cmake_args=(
  "-B=build"
  "-G=Unix Makefiles"
  "-S=."
  "-DCMAKE_BUILD_TYPE=Release"
  "-DSUNSHINE_PUBLISHER_NAME=copr:pvermeer:sunshine"
  "-DSUNSHINE_PUBLISHER_WEBSITE=https://copr.fedorainfracloud.org/coprs/pvermeer/sunshine"
  "-DSUNSHINE_PUBLISHER_ISSUE_URL=https://github.com/PVermeer/copr_sunshine/issues"
  "-DCMAKE_INSTALL_PREFIX=%{_prefix}"
  "-DSUNSHINE_ASSETS_DIR=%{_datadir}/sunshine"
  "-DSUNSHINE_EXECUTABLE_PATH=%{_bindir}/sunshine"
  "-DBUILD_DOCS=OFF"
  "-DBUILD_TESTS=OFF"
  "-DBUILD_WERROR=OFF"
  "-DBOOST_USE_STATIC=OFF"
  "-DSUNSHINE_ENABLE_X11=ON"
  "-DSUNSHINE_ENABLE_WAYLAND=ON"
  "-DSUNSHINE_ENABLE_DRM=ON"
  "-DSUNSHINE_ENABLE_PORTAL=ON"
  "-DSUNSHINE_ENABLE_VULKAN=ON"
  "-DSUNSHINE_ENABLE_KWIN=ON"
  "-DSUNSHINE_ENABLE_VAAPI=ON"
  "-DSUNSHINE_ENABLE_CUDA=ON"
  "-DCMAKE_CUDA_COMPILER=%{cudadir}/bin/nvcc"
  "-DCMAKE_CUDA_HOST_COMPILER=%{cudadir}/bin/%{_arch}-conda-linux-gnu-g++"
  "-DSUNSHINE_CUDA_LIBRARY_PATH=%{cudadir}/lib"
)
cmake "${cmake_args[@]}"
make -j$(nproc) -C "build"

%install
cd %{sourcedir}/build
%make_install

# Keep old service with symlink
if [ ! -f %{buildroot}%{_userunitdir}/%{service_alias} ] \
  && [ -f %{buildroot}%{_userunitdir}/%{service_file} ]; \
then
  ln -s %{service_file} %{buildroot}%{_userunitdir}/%{service_alias}
fi

# Install service overrides to start properly on more targets
install -Dm0644 %{coprdir}/sources/%{service_override} %{buildroot}%{_userunitdir}/%{service_file}.d/override.conf
install -Dm0644 %{coprdir}/sources/%{service_override} %{buildroot}%{_userunitdir}/%{service_alias}.d/override.conf

# Re-enable Sunshine for users who already have it enabled when the user service changes.
install -Dm0644 %{coprdir}/sources/%{reenable_service} %{buildroot}%{_userunitdir}/%{reenable_service}

%check
for file in \
  "%{_userunitdir}/%{service_alias}" \
  "%{_userunitdir}/%{service_file}" \
  "%{_userunitdir}/%{service_alias}.d/override.conf" \
  "%{_userunitdir}/%{service_file}.d/override.conf" \
  "%{_userunitdir}/%{reenable_service}"
do
  if [ ! -f "%{buildroot}${file}" ]; then
    echo "Error: missing ${file}" >&2
    exit 1
  fi
done

%post
if ! command -v rpm-ostree >/dev/null 2>&1; then
  modprobe uhid || :
  udevadm control --reload-rules || :
  udevadm trigger || :
fi
%systemd_user_post %{service_alias}
%systemd_user_post %{reenable_service}

%preun
%systemd_user_preun %{service_alias}
%systemd_user_preun %{reenable_service}

%postun
if ! command -v rpm-ostree >/dev/null 2>&1; then
  udevadm control --reload-rules || :
fi
%systemd_user_postun_with_restart %{service_alias}
%systemd_user_postun_with_restart %{reenable_service}

%files
%caps(cap_sys_admin,cap_sys_nice+p) %{_bindir}/sunshine
%{_userunitdir}/%{service_alias}
%{_userunitdir}/%{service_file}
%{_userunitdir}/%{service_alias}.d/override.conf
%{_userunitdir}/%{service_file}.d/override.conf
%{_userunitdir}/%{reenable_service}
%{_udevrulesdir}/*-sunshine.rules
%{_modulesloaddir}/*-sunshine.conf
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/scalable/**/*.svg
%{_datadir}/metainfo/*.metainfo.xml
%{_datadir}/sunshine/**
