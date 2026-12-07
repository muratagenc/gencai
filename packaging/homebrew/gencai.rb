# Copyright 2026 Murat A. Genc. Apache-2.0.
class gencai < Formula
  desc "Statically checked language with exact money and friendly errors"
  homepage "https://github.com/muratagenc/gencai"
  url "https://github.com/muratagenc/gencai/archive/refs/tags/v@VERSION@.tar.gz"
  sha256 "@SOURCE_SHA256@"
  license "Apache-2.0"

  depends_on "python@3.12"

  def install
    libexec.install "gencai", "examples", "LICENSE", "NOTICE", "AUTHORS.md"
    (bin/"gencai").write <<~SH
      #!/bin/sh
      PYTHONPATH="#{libexec}${PYTHONPATH:+:$PYTHONPATH}"
      export PYTHONPATH
      exec "#{Formula["python@3.12"].opt_bin}/python3.12" -m gencai "$@"
    SH
    (bin/"gencai").chmod 0755
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/gencai --version")
    system bin/"gencai", "hw", "--no-save"
    assert_match "Hello from gencai", shell_output("#{bin}/gencai run #{libexec}/examples/hello.gai")
  end
end
