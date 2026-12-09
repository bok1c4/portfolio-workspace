package railwayverify

import (
	"context"
	"encoding/json"
	"fmt"
	"sort"

	"github.com/bok1c4/portfolio-workspace/platform/internal/keyrecord"
)

// KeyNames reads which variable NAMES a Railway service holds, for
// `platformctl keys check` (R-006, R-041; design "Keys on the hosts"). It
// implements keyrecord.HostNames.
//
// Railway's API has no call that lists names alone: `variables` answers a
// map from name to value. The design allows this ("asks the host for names
// only where the API allows, and otherwise discards values unread and never
// prints them"): the answer is decoded straight into a map whose values are
// never looked at, only its keys are kept, and no error quotes an answer
// (query reports steps and HTTP statuses only). `unrendered: true` asks for
// references as written, so no value of another service is resolved.
type KeyNames struct {
	Client Client
	ids    map[string]string // service name -> id, read once
}

// KeyNames returns the variable names of the service called name in the
// client's project and environment, sorted; keyrecord.ErrServiceNotFound
// when the project has no service of that name.
func (k *KeyNames) KeyNames(ctx context.Context, service string) ([]string, error) {
	if !idForm.MatchString(k.Client.Project) || !idForm.MatchString(k.Client.Environment) {
		return nil, fmt.Errorf("%w: the project and environment must be Railway ids", ErrRead)
	}
	if k.ids == nil {
		var proj struct {
			Project struct {
				Services struct {
					Edges []struct {
						Node struct{ ID, Name string } `json:"node"`
					} `json:"edges"`
				} `json:"services"`
			} `json:"project"`
		}
		if err := k.Client.query(ctx, "project services", fmt.Sprintf(`{ project(id: %q) { services { edges { node { id name } } } } }`, k.Client.Project), &proj); err != nil {
			return nil, err
		}
		k.ids = map[string]string{}
		for _, e := range proj.Project.Services.Edges {
			k.ids[e.Node.Name] = e.Node.ID
		}
	}
	id, ok := k.ids[service]
	if !ok {
		return nil, keyrecord.ErrServiceNotFound
	}
	var vars struct {
		// The values are decoded as raw JSON and never read.
		Variables map[string]json.RawMessage `json:"variables"`
	}
	q := fmt.Sprintf(`{ variables(projectId: %q, environmentId: %q, serviceId: %q, unrendered: true) }`,
		k.Client.Project, k.Client.Environment, id)
	if err := k.Client.query(ctx, "service variables", q, &vars); err != nil {
		return nil, err
	}
	names := make([]string, 0, len(vars.Variables))
	for n := range vars.Variables {
		names = append(names, n)
	}
	vars.Variables = nil
	sort.Strings(names)
	return names, nil
}
