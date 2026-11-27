#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../include/html_parser.h"
#include "../include/web_page.h"


int main()
{
    char url[500];

    char command[800];

    char title[200];

    char html_file[200];

    char text_file[200];


    printf(
        "====================================\n"
    );

    printf(
        "        MINI WEB FETCHER\n"
    );

    printf(
        "====================================\n\n"
    );


    printf(
        "Enter website URL: "
    );


    if (
        fgets(
            url,
            sizeof(url),
            stdin
        ) == NULL
    )
    {
        printf(
            "Could not read URL.\n"
        );

        return 1;
    }


    url[
        strcspn(
            url,
            "\r\n"
        )
    ] = '\0';


    if (
        strlen(url) == 0
    )
    {
        printf(
            "URL cannot be empty.\n"
        );

        return 1;
    }


    /*
        Create unique filenames
        using the current number
        of saved pages.
    */

    WebPage pages[MAX_PAGES];

    int page_count =
        load_web_pages(
            pages
        );


    if (
        page_count >= MAX_PAGES
    )
    {
        printf(
            "Maximum number of pages reached.\n"
        );

        return 1;
    }


    snprintf(
        html_file,
        sizeof(html_file),
        "pages/page%d.html",
        page_count + 1
    );


    snprintf(
        text_file,
        sizeof(text_file),
        "pages/page%d.txt",
        page_count + 1
    );


    printf(
        "\nDownloading webpage...\n\n"
    );


    snprintf(
        command,
        sizeof(command),
        "curl.exe -L -o \"%s\" \"%s\"",
        html_file,
        url
    );


    int result =
        system(
            command
        );


    if (
        result != 0
    )
    {
        printf(
            "\nFailed to download webpage.\n"
        );

        return 1;
    }


    printf(
        "\nWebpage downloaded successfully!\n"
    );


    printf(
        "Saved as: %s\n",
        html_file
    );


    printf(
        "\nParsing HTML...\n"
    );


    extract_text(
        html_file,
        text_file
    );


    extract_title(
        html_file,
        title,
        sizeof(title)
    );


    save_web_page(
        url,
        title,
        text_file
    );


    printf(
        "\nWebpage information saved:\n"
    );


    printf(
        "URL   : %s\n",
        url
    );


    printf(
        "Title : %s\n",
        title
    );


    printf(
        "Text  : %s\n",
        text_file
    );


    printf(
        "\nWebpage processing completed.\n"
    );


    return 0;
}