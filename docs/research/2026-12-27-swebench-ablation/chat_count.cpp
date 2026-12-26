// Offline vocabulary-only chat rendering and token count using pinned llama.cpp.
#include "chat.h"
#include "common.h"
#include "llama.h"
#include <iostream>
#include <iterator>
#include <string>

int main(int argc, char ** argv) {
    if (argc != 2) return 2;
    llama_backend_init();
    auto p = llama_model_default_params();
    p.vocab_only = true;
    auto * model = llama_model_load_from_file(argv[1], p);
    if (!model) return 3;
    auto tmpls = common_chat_templates_init(model, "");
    std::string input;
    while (std::getline(std::cin, input)) {
        try {
            auto body = common_json::parse(input);
            common_chat_templates_inputs inputs;
            inputs.messages = common_chat_msgs_parse_oaicompat(body.at("messages"));
            inputs.json_schema = body.at("response_format").at("json_schema").at("schema").dump();
            inputs.use_jinja = true;
            inputs.enable_thinking = true;
            inputs.chat_template_kwargs["enable_thinking"] = "true";
            inputs.add_generation_prompt = true;
            auto rendered = common_chat_templates_apply(tmpls.get(), inputs).prompt.str();
            auto tokens = common_tokenize(llama_model_get_vocab(model), rendered, true, true);
            std::cout << tokens.size() << std::endl;
        } catch (const std::exception & e) {
            std::cerr << e.what() << "\n";
            std::cout << "-1" << std::endl;
        }
    }
    llama_model_free(model);
    return 0;
}
