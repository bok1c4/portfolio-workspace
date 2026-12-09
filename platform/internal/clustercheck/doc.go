// Package clustercheck checks the declared state of the stage 2 cluster,
// platform/cluster/, before a change to it can be merged (R-065, R-069,
// R-072, R-076; platform/docs/design-stage-2.md, "A change to the declared
// state").
//
// It works on manifests already rendered (the command renders each
// Application's folder with `kubectl kustomize`), so every rule here is
// tested without a cluster or a network.
package clustercheck
