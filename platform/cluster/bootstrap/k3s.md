# Installing k3s (task T-44)

The one step of the cluster that is not declared in Git: k3s itself. The
owner runs the commands marked **Owner**, because they need the machine's
administrator rights; the setup session shows each one first and checks the
result. Nothing here describes the machine (R-082).

- Version: **v1.37.3+k3s1** (the stable channel on 2026-12-09). kubectl in
  `.github/scripts/install-cluster-tools.sh` is the same minor version.
- Installer: `install.sh` from the k3s repository at that tag, SHA-256
  `ed01f89fd977bf20ac1516bbebf8370bf3ddbaa55dac8aba610956a4c78cc00b`
  (read 2026-12-09). The installer itself checks the k3s binary against
  the release's checksums.

## Where it runs

Every command below runs on the cluster's node, which the owner prepares
beforehand; how is not written here (R-082). What the node needs:

- it starts by itself when the home server starts (R-063);
- a stable address, because k3s keeps the node's address;
- outbound internet, for images;
- nothing inbound: visitors come only through the tunnel (R-071).

## Configuration

Written before the install, at `/etc/rancher/k3s/config.yaml`:

```yaml
# Nothing enters the cluster except through the tunnel (R-071), so k3s's
# bundled ingress and load balancer are not wanted.
disable:
  - traefik
  - servicelb
# The admin file is readable by its owner only; it is copied for the
# owner's user below.
write-kubeconfig-mode: "0600"
# Secrets are encrypted at rest in k3s's datastore.
secrets-encryption: true
# R-070: logs kept on the node stay small: at most 3 files of 10 MiB for
# each container.
kubelet-arg:
  - container-log-max-size=10Mi
  - container-log-max-files=3
```

## Steps

1. **Owner**: write the file above (it needs administrator rights).
2. **Owner**: download the installer at the pinned tag and check it:

   ```bash
   curl -sfLo /tmp/k3s-install.sh 'https://raw.githubusercontent.com/k3s-io/k3s/v1.37.3%2Bk3s1/install.sh'
   echo 'ed01f89fd977bf20ac1516bbebf8370bf3ddbaa55dac8aba610956a4c78cc00b  /tmp/k3s-install.sh' | sha256sum --check
   ```

3. **Owner**: install that version:

   ```bash
   sudo env INSTALL_K3S_VERSION='v1.37.3+k3s1' sh /tmp/k3s-install.sh
   ```

4. **Owner**: give the owner's own user a copy of the admin file, readable
   by that user only:

   ```bash
   mkdir -p ~/.kube && sudo install -m 0600 -o "$(id -u)" -g "$(id -g)" /etc/rancher/k3s/k3s.yaml ~/.kube/config
   ```

5. Session: `kubectl get nodes` shows one node, `Ready` (R-063).

Then `bootstrap/argocd/` (T-45).

## Rebuilding (R-068, drill T-51)

In this order; drill T-51 took 2 min 38 s from the uninstall to the
health address reporting ready (2026-12-10).

1. **Owner**: `sudo /usr/local/bin/k3s-uninstall.sh` on the node removes
   k3s, everything on the cluster and `/etc/rancher/k3s`, so the
   configuration file is written again.
2. **Owner**: the install steps above: the configuration file, the
   checked installer at the pinned version, the admin file.
3. **Owner**: restore the sealing key before anything else is installed
   (design, "A key on the cluster"). Decrypt the backup where its
   decryption key is kept, bring the plain file to the node without
   printing it (mode 600), `kubectl apply -f` it, and `shred -u` the copy
   on the node at once. The backup applies as it is, with the old
   cluster's metadata still in it. Check that the one key Secret in
   `kube-system` has the backup's name, and that its certificate
   matches `../sealed-secrets-cert.pem`.
4. Argo CD from `bootstrap/argocd/` (`kubectl apply -k ...
   --server-side --force-conflicts`, after `sha256sum -c` of
   `../vendor.sha256`), then `bootstrap/root.yaml`. The sealed secrets
   open with the restored key; no new key is made.
