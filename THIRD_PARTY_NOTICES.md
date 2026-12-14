# Third-party notices

This package depends on third-party Python libraries at runtime. None
of their code is bundled; all are declared in `requirements.txt` and
installed from PyPI.

| Library | License | Upstream |
|---------|---------|----------|
| numpy | BSD-3-Clause | https://numpy.org/ |
| scipy | BSD-3-Clause | https://scipy.org/ |
| pandas | BSD-3-Clause | https://pandas.pydata.org/ |
| matplotlib | Matplotlib License (BSD-compatible) | https://matplotlib.org/ |
| networkx | BSD-3-Clause | https://networkx.org/ |
| pyyaml | MIT | https://pyyaml.org/ |
| pyarrow | Apache-2.0 | https://arrow.apache.org/ |
| pytest | MIT | https://pytest.org/ |

All of the above are commonly used, widely audited scientific Python
libraries. The MIT license governing *this* package does not purport
to relicense any third-party component.

If you redistribute this package together with its dependencies (e.g.,
in a Docker image or offline bundle), reproduce the corresponding
upstream notices as required by each dependency's license.
