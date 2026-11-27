#include <stdio.h>
#include "../include/html_parser.h"

int main()
{
    printf("====================================\n");
    printf("        HTML TEXT EXTRACTOR\n");
    printf("====================================\n\n");

    extract_text(
        "webpage.html",
        "webpage.txt"
    );

    return 0;
}