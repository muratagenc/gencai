# Copyright 2026 Murat A. Genc. Apache-2.0.
Name:           gencai
Version:        @VERSION@
Release:        1%{?dist}
Summary:        gencai programming language toolchain
License:        Apache-2.0
URL:            https://github.com/muratagenc/gencai
Source0:        https://github.com/muratagenc/gencai/archive/refs/tags/v%{version}.tar.gz
Source1:        gencai-rpm
BuildArch:      noarch
# rename-compat (D-047): replaces the pre-rename package
Obsoletes:      excession < 0.1.1
# rename-compat
Provides:       excession = %{version}-%{release}
Requires:       python3 >= 3.10

%description
Statically checked language with exact decimal money, friendly diagnostics,
Python interop, and the gencai hardware profiler.

%prep
%setup -q -n gencai-%{version}

%build
# Pure Python; no build step.

%install
rm -rf %{buildroot}
mkdir -p %{buildroot}/%{_datadir}/gencai %{buildroot}/%{_bindir}
cp -a gencai examples %{buildroot}/%{_datadir}/gencai/
install -m 0755 %{SOURCE1} %{buildroot}/%{_bindir}/gencai
mkdir -p %{buildroot}/%{_mandir}/man1
install -m 0644 packaging/debian/gencai.1 %{buildroot}/%{_mandir}/man1/gencai.1
gzip -9 %{buildroot}/%{_mandir}/man1/gencai.1
mkdir -p %{buildroot}/%{_datadir}/bash-completion/completions
install -m 0644 packaging/debian/gencai.bash %{buildroot}/%{_datadir}/bash-completion/completions/gencai
mkdir -p %{buildroot}/%{_datadir}/zsh/site-functions
install -m 0644 packaging/debian/gencai.zsh %{buildroot}/%{_datadir}/zsh/site-functions/_exc
mkdir -p %{buildroot}/%{_datadir}/fish/vendor_completions.d
install -m 0644 packaging/debian/gencai.fish %{buildroot}/%{_datadir}/fish/vendor_completions.d/gencai.fish

%check
PYTHONPATH=. python3 -m unittest discover -s tests -t .

%files
%license LICENSE NOTICE AUTHORS.md
%doc README.md
%{_bindir}/gencai
%{_datadir}/gencai/
%{_mandir}/man1/gencai.1.gz
%{_datadir}/bash-completion/completions/gencai
%{_datadir}/zsh/site-functions/_exc
%{_datadir}/fish/vendor_completions.d/gencai.fish

%changelog
* Thu Jan 01 2026 Murat A. Genc <11024858+muratagenc@users.noreply.github.com> - @VERSION@-1
- Release @VERSION@; maintainer scripts do not run hardware probes.
