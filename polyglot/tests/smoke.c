#include <dlfcn.h>
#include <rime_api.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
  const char *plugin = getenv("LRIME_LUA_SO");
  if (plugin && !dlopen(plugin, RTLD_NOW | RTLD_GLOBAL)) {
    fprintf(stderr, "%s\n", dlerror());
    return 3;
  }
  const char *shared = getenv("LRIME_SHARED");
  const char *user = getenv("LRIME_USER");
  if (!shared || !user || argc < 2) return 4;
  RimeApi *a = rime_get_api();
  RIME_STRUCT(RimeTraits, traits);
  const char *modules[] = { "default", "lua", NULL };
  traits.modules = modules;
  traits.shared_data_dir = shared;
  traits.user_data_dir = user;
  traits.app_name = "rime.lrime_smoke";
  traits.min_log_level = 2;
  a->setup(&traits);
  a->initialize(&traits);
  if (!strcmp(argv[1], "deploy")) {
    if (a->start_maintenance(True)) a->join_maintenance_thread();
    a->finalize();
    return 0;
  }

  RimeSessionId session = a->create_session();
  if (!a->select_schema(session, "lrime_polyglot")) return 2;
  a->set_option(session, "simplification", !strcmp(argv[1], "simplified"));
  for (int i = 2; i < argc; i++) {
    a->clear_composition(session);
    a->simulate_key_sequence(session, argv[i]);
    printf("[%s]\n", argv[i]);
    RIME_STRUCT(RimeCommit, commit);
    if (a->get_commit(session, &commit)) {
      printf("@commit\t%s\n", commit.text);
      a->free_commit(&commit);
    }
    RimeCandidateListIterator it;
    if (a->candidate_list_begin(session, &it)) {
      for (int k = 0; k < 32 && a->candidate_list_next(&it); k++)
        printf("%d\t%s\t%s\n", it.index+1, it.candidate.text,
               it.candidate.comment ? it.candidate.comment : "");
      a->candidate_list_end(&it);
    }
  }
  a->destroy_session(session);
  a->finalize();
  return 0;
}
