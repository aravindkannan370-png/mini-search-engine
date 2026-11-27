#include <stdio.h>
#include <string.h>
#include <ctype.h>

#include "../include/link_parser.h"


int is_web_url(const char *url)
{
    if (strncmp(url, "http://", 7) == 0)
    {
        return 1;
    }

    if (strncmp(url, "https://", 8) == 0)
    {
        return 1;
    }

    return 0;
}


int extract_links(
    const char *html_file,
    char links[][MAX_URL_LENGTH]
)
{
    FILE *file = fopen(
        html_file,
        "r"
    );

    if (file == NULL)
    {
        printf("Could not open HTML file.\n");
        return 0;
    }


    int link_count = 0;

    char line[10000];


    while (
        fgets(
            line,
            sizeof(line),
            file
        ) != NULL
    )
    {
        char *position = line;


        while (
            (position = strstr(position, "href")) != NULL
        )
        {
            /*
                Make sure this is actually
                the word href and not part
                of another word.
            */
            if (
                position > line &&
                isalnum(
                    (unsigned char)position[-1]
                )
            )
            {
                position += 4;
                continue;
            }


            position += 4;


            /*
                Skip spaces
            */
            while (
                *position != '\0' &&
                isspace(
                    (unsigned char)*position
                )
            )
            {
                position++;
            }


            /*
                Expect =
            */
            if (*position != '=')
            {
                continue;
            }


            position++;


            /*
                Skip spaces after =
            */
            while (
                *position != '\0' &&
                isspace(
                    (unsigned char)*position
                )
            )
            {
                position++;
            }


            char url[MAX_URL_LENGTH];

            int length = 0;


            /*
                Double quoted URL
            */
            if (*position == '"')
            {
                position++;


                while (
                    *position != '\0' &&
                    *position != '"' &&
                    length < MAX_URL_LENGTH - 1
                )
                {
                    url[length++] = *position;
                    position++;
                }
            }


            /*
                Single quoted URL
            */
            else if (*position == '\'')
            {
                position++;


                while (
                    *position != '\0' &&
                    *position != '\'' &&
                    length < MAX_URL_LENGTH - 1
                )
                {
                    url[length++] = *position;
                    position++;
                }
            }


            /*
                Unquoted URL

                Example:

                href=https://example.com
            */
            else
            {
                while (
                    *position != '\0' &&
                    !isspace(
                        (unsigned char)*position
                    ) &&
                    *position != '>' &&
                    length < MAX_URL_LENGTH - 1
                )
                {
                    url[length++] = *position;
                    position++;
                }
            }


            url[length] = '\0';


            /*
                Only accept HTTP/HTTPS
            */
            if (
                length > 0 &&
                is_web_url(url)
            )
            {
                int duplicate = 0;


                /*
                    Check duplicate
                */
                for (
                    int i = 0;
                    i < link_count;
                    i++
                )
                {
                    if (
                        strcmp(
                            links[i],
                            url
                        ) == 0
                    )
                    {
                        duplicate = 1;
                        break;
                    }
                }


                if (
                    !duplicate &&
                    link_count < MAX_LINKS
                )
                {
                    strcpy(
                        links[link_count],
                        url
                    );

                    link_count++;
                }
            }


            /*
                Continue searching after
                this href.
            */
            if (*position != '\0')
            {
                position++;
            }
        }
    }


    fclose(file);

    return link_count;
}