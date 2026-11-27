#ifndef HTML_PARSER_H
#define HTML_PARSER_H

void extract_text(
    const char *input_file,
    const char *output_file
);

void extract_title(
    const char *input_file,
    char *title,
    int title_size
);

#endif