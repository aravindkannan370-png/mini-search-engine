
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>

#include "../include/web_page.h"

#define METADATA_FILE "webpages.txt"
#define TEMP_FILE "webpages.tmp"


/* Load webpage metadata from the file. */
int load_web_pages(WebPage pages[])
{
    FILE *file = fopen(METADATA_FILE, "r");

    if (file == NULL)
    {
        return 0;
    }

    int count = 0;
    char line[1000];

    while (count < MAX_PAGES &&
           fgets(line, sizeof(line), file) != NULL)
    {
        line[strcspn(line, "\r\n")] = '\0';

        char *url = strtok(line, "|");
        char *title = strtok(NULL, "|");
        char *text_file = strtok(NULL, "|");

        if (url == NULL || title == NULL || text_file == NULL)
        {
            continue;
        }

        snprintf(
            pages[count].url,
            sizeof(pages[count].url),
            "%s",
            url
        );

        snprintf(
            pages[count].title,
            sizeof(pages[count].title),
            "%s",
            title
        );

        snprintf(
            pages[count].text_file,
            sizeof(pages[count].text_file),
            "%s",
            text_file
        );

        count++;
    }

    fclose(file);

    return count;
}


/* Save a webpage without retaining duplicate URLs. */
void save_web_page(
    const char *url,
    const char *title,
    const char *text_file
)
{
    WebPage pages[MAX_PAGES];
    WebPage unique[MAX_PAGES];

    int count = load_web_pages(pages);
    int unique_count = 0;
    int found = 0;

    /* Deduplicate existing records by URL. */
    for (int i = 0; i < count; i++)
    {
        int duplicate = 0;

        for (int j = 0; j < unique_count; j++)
        {
            if (strcmp(unique[j].url, pages[i].url) == 0)
            {
                duplicate = 1;
                break;
            }
        }

        /* Keep only the first record for each URL. */
        if (duplicate)
        {
            continue;
        }

        if (unique_count >= MAX_PAGES)
        {
            break;
        }

        unique[unique_count] = pages[i];

        /* Refresh the record if this is the URL being saved. */
        if (strcmp(unique[unique_count].url, url) == 0)
        {
            snprintf(
                unique[unique_count].title,
                sizeof(unique[unique_count].title),
                "%s",
                title
            );

            snprintf(
                unique[unique_count].text_file,
                sizeof(unique[unique_count].text_file),
                "%s",
                text_file
            );

            found = 1;
        }

        unique_count++;
    }

    /* Add a new URL if it was not already present. */
    if (!found && unique_count < MAX_PAGES)
    {
        snprintf(
            unique[unique_count].url,
            sizeof(unique[unique_count].url),
            "%s",
            url
        );

        snprintf(
            unique[unique_count].title,
            sizeof(unique[unique_count].title),
            "%s",
            title
        );

        snprintf(
            unique[unique_count].text_file,
            sizeof(unique[unique_count].text_file),
            "%s",
            text_file
        );

        unique_count++;
    }
    else if (!found)
    {
        printf("Metadata limit reached; URL was not saved.\n");
        return;
    }

    /* Write the deduplicated records to a temporary file. */
    FILE *file = fopen(TEMP_FILE, "w");

    if (file == NULL)
    {
        printf("Could not create temporary metadata file.\n");
        return;
    }

    int write_failed = 0;

    for (int i = 0; i < unique_count; i++)
    {
        if (fprintf(
                file,
                "%s|%s|%s\n",
                unique[i].url,
                unique[i].title,
                unique[i].text_file
            ) < 0)
        {
            write_failed = 1;
            break;
        }
    }

    if (fclose(file) != 0)
    {
        write_failed = 1;
    }

    if (write_failed)
    {
        printf("Could not write webpage metadata completely.\n");
        remove(TEMP_FILE);
        return;
    }

    /*
       On Windows, rename() generally cannot replace an existing file.
       The original metadata backup should be kept until this is verified.
    */
    if (remove(METADATA_FILE) != 0 && errno != ENOENT)
    {
        printf("Could not replace existing metadata file.\n");
        remove(TEMP_FILE);
        return;
    }

    if (rename(TEMP_FILE, METADATA_FILE) != 0)
    {
        printf("Could not rename temporary metadata file.\n");
        printf("If necessary, restore webpages_backup.txt.\n");
        return;
    }
}
